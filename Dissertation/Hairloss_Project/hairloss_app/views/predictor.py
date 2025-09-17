from django.http import HttpResponse
from django.shortcuts import render, redirect
from .forms import PredictionForm
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.image import img_to_array
import numpy as np
import cv2
import os
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import joblib
import uuid
import datetime
from sklearn.preprocessing import StandardScaler
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from django.contrib.auth.decorators import login_required
from ..models import Prediction, UserProfile
from django.utils.safestring import mark_safe
import json



def index(request):
    return HttpResponse("Hello, world. You're at the polls index.")
    
# Load model once
model = load_model(os.path.join('hairloss_app', 'risk_model.h5'))  # Your trained model file

risk_labels = ['Low Risk', 'Moderate Risk', 'High Risk']

# Image preprocessing helper
def preprocess_image(image_file):
    image = cv2.imdecode(np.frombuffer(image_file.read(), np.uint8), cv2.IMREAD_COLOR)
    image = cv2.resize(image, (128, 128)) / 255.0
    return np.expand_dims(image, axis=0)

# View

scaler = StandardScaler()  # NOTE: You should load fitted scaler if used

def predict_view(request):
    result = None
    if request.method == 'POST':
        form = PredictionForm(request.POST, request.FILES)
        if form.is_valid():
            img_array = preprocess_image(request.FILES['image'])
            tabular = np.array([
                float(form.cleaned_data['sebum']),
                float(form.cleaned_data['ph']),
                float(form.cleaned_data['hydration']),
                float(form.cleaned_data['microbial_index'])
            ]).reshape(1, -1)
            tabular = scaler.fit_transform(tabular)  # Use saved scaler in practice
            prediction = model.predict([img_array, tabular])
            risk = risk_labels[np.argmax(prediction)]

            result = f"Predicted Hair Loss Risk: {risk}"
            form.save(commit=False).predicted_risk = risk  # Optional save

    else:
        form = PredictionForm()
    return render(request, 'predictor/predict.html', {'form': form, 'result': result})




# Load model and scaler
model = load_model('hairloss_app/hair_risk_model.h5')
scaler = joblib.load('hairloss_app/scaler.pkl')
label_encoder = joblib.load('hairloss_app/label_encoder.pkl')

PREDICTION_HISTORY = []


@csrf_exempt
def predict_risk(request):
    user_id = request.session.get('user_id')
    print(f"Inside pedict Id : {user_id}")
    if not user_id:
        return redirect("login")
    user = UserProfile.objects.get(id=user_id)
    if request.method == 'POST':
        try:
            # Get inputs
            print("Get inputs")
            image_file = request.FILES['image']
            sebum = float(request.POST['sebum'])
            ph = float(request.POST['pH'])
            hydration = float(request.POST['hydration'])
            microbe = float(request.POST['microbial_index'])

            # Preprocess image
            print("Preprocess image")
            img_array = cv2.imdecode(np.frombuffer(image_file.read(), np.uint8), cv2.IMREAD_COLOR)
            img_array = cv2.resize(img_array, (128, 128))
            img_array = img_array / 255.0
            img_array = np.expand_dims(img_array, axis=0)

            # Preprocess tabular
            tabular_data = np.array([[sebum, ph, hydration, microbe]])
            tabular_scaled = scaler.transform(tabular_data)

            # Predict
            prediction = model.predict([img_array, tabular_scaled])
            class_index = np.argmax(prediction, axis=1)[0]
            predicted_label = label_encoder.inverse_transform([class_index])[0]

            # Save for this user
            print("Save for this user")
            prediction_record = Prediction.objects.create(
                user=user,
                risk=predicted_label,
                sebum=sebum,
                pH=ph,
                hydration=hydration,
                microbial_index=microbe
            )

            # Explanation (basic version)
            explanation = f"The model predicted '{predicted_label}' risk based on scalp image features and values: Sebum={sebum}, pH={ph}, Hydration={hydration}, Microbial Index={microbe}."

            # Recommendations
            if predicted_label == "Low":
                recommendations = "Your scalp is in great shape! Continue eating a balanced diet, drinking plenty of water, and keeping an active lifestyle to support strong, healthy hair."
                
            elif predicted_label == "Medium":
                recommendations = "Moderate risk detected. Incorporate protein-rich foods, reduce chemical treatments, and maintain a regular hair care routine."
                
            else:  # High risk
                recommendations = "Your scalp is severely compromised, so use gentle, pH-balanced shampoos, maintain hydration, avoid harsh treatments, and support recovery with nourishing oils and a protein-rich diet."
               

            # Store history
            # prediction_id = str(uuid.uuid4())
            # Fetch only this user’s last 5 predictions
            history = Prediction.objects.filter(user=user).order_by("-date")[:5]
            # Reverse them for ascending order in the chart
            history = history[::-1]
             # Prepare data for chart
            dates = [p.date.strftime("%Y-%m-%d") for p in history]
            # If risk_level is text (Low/Medium/High), map to numbers
            risk_map = {"Low": 0, "Medium": 1, "High": 2}
            risks = [risk_map.get(p.risk, 0) for p in history]

            return render(request, "result.html", {
                "predicted_risk": predicted_label,
                "explanation": explanation,
                "recommendations": recommendations,
                # "prediction_id": prediction_id,
                "history": history,  # show last 5
                "dates": json.dumps(dates),   # ✅ JSON-safe array
                "risks": json.dumps(risks)
            })

        except Exception as e:
            return JsonResponse({"status": "error", "message": str(e)})

    # GET: show form 
    # history = Prediction.objects.filter(user=request.user).order_by("date")[:5]
    return render(request, "predict.html")




def download_report(request):
    # pred_id = request.GET.get("id")
    user_id=request.session["user_id"]
    try:
        record = Prediction.objects.order_by('-date').first()
        user_record = UserProfile.objects.get(id=user_id)
    except Prediction.DoesNotExist:
        return HttpResponse("Report not found.", status=404)

    # Create PDF
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="hair_risk_report_{user_id}.pdf"'

    doc = SimpleDocTemplate(response)
    styles = getSampleStyleSheet()
    content = [
        Paragraph("Hair Loss Risk Prediction Report", styles['Title']),
        Spacer(1, 20),
        Paragraph(f"First Name: {user_record.first_name}", styles['Normal']),
        Paragraph(f"Email: {user_record.email}", styles['Normal']),
        Paragraph(f"Date: {record.date.strftime('%d/%m/%Y %H.%M')}", styles['Normal']),
        Paragraph(f"Predicted Risk: <b>{record.risk}</b>", styles['Normal']),
        Spacer(1, 10),
        Paragraph("Details:", styles['Heading2']),
        Paragraph(f"Sebum: {record.sebum}", styles['Normal']),
        Paragraph(f"pH: {record.pH}", styles['Normal']),
        Paragraph(f"Hydration: {record.hydration}", styles['Normal']),
        Paragraph(f"Microbial Index: {record.microbial_index}", styles['Normal']),
    ]
    doc.build(content)

    return response

# @csrf_exempt
# def predict_risk(request):
#     if request.method == 'POST':
#         try:
#             image_file = request.FILES['image']
#             sebum = float(request.POST['sebum'])
#             ph = float(request.POST['pH'])
#             hydration = float(request.POST['hydration'])
#             microbe = float(request.POST['microbial_index'])

#             # Preprocess image
#             img_array = cv2.imdecode(np.fromstring(image_file.read(), np.uint8), cv2.IMREAD_COLOR)
#             img_array = cv2.resize(img_array, (128, 128))
#             img_array = img_array / 255.0
#             img_array = np.expand_dims(img_array, axis=0)

#             # Preprocess tabular
#             tabular_data = np.array([[sebum, ph, hydration, microbe]])
#             tabular_scaled = scaler.transform(tabular_data)

#             # Predict
#             prediction = model.predict([img_array, tabular_scaled])
#             class_index = np.argmax(prediction, axis=1)[0]
#             predicted_label = label_encoder.inverse_transform([class_index])[0]

#             return render(request,"result.html",{"status": "success", "predicted_risk": predicted_label})

#         except Exception as e:
#             return JsonResponse({"status": "error", "message": str(e)})

#     return JsonResponse({"status": "error", "message": "Invalid request method."})
