from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import redirect, render
from ..models import UserProfile
from .forms import RegisterForm
from django.contrib import messages



# Registration
def register_view(request):
    if request.method == "POST":
        first_name = request.POST.get("first_name").strip()
        email = request.POST.get("email").strip()

        if UserProfile.objects.filter(email=email).exists():
            messages.error(request, "Email already registered. Please login.")
            return redirect("login")

        user = UserProfile.objects.create(first_name=first_name, email=email)
        request.session['user_id'] = user.id  # Auto login after registration
        messages.success(request, f"Welcome, {first_name}!")
        return render(request, "predict.html")

    return render(request, "register.html")


# Login
def login_view(request):
    if request.method == "POST":
        email = request.POST.get("email").strip()
        first_name = request.POST.get("first_name").strip()
        
        try:
            user = UserProfile.objects.get(first_name=first_name,email=email)
            request.session['user_id'] = user.id
            print(f"Id : {request.session['user_id']}")
            messages.success(request, f"Welcome back, {user.first_name}!")
            return render(request, "predict.html")
        except UserProfile.DoesNotExist:
            messages.error(request, "Email not registered. Please register first.")
            return redirect("register")

    return render(request, "login.html")


# Logout
def logout_view(request):
    request.session.flush()
    messages.success(request, "You have been logged out.")
    return redirect("login")
