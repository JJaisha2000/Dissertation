# from django.db import models


# class PredictionRecord(models.Model):
#     image = models.ImageField(upload_to='scalp_images/')
#     sebum = models.FloatField()
#     ph = models.FloatField()
#     hydration = models.FloatField()
#     microbial_index = models.FloatField()
#     predicted_risk = models.CharField(max_length=50)
#     timestamp = models.DateTimeField(auto_now_add=True)

from django.db import models
from django.contrib.auth.models import User
import uuid



class UserProfile(models.Model):
    id = models.BigAutoField(primary_key=True)
    first_name = models.CharField(max_length=50)
    email = models.EmailField(unique=True)

    def __str__(self):
        return self.first_name
    

class Prediction(models.Model):
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(UserProfile, models.DO_NOTHING, blank=True, null=True)
    date = models.DateTimeField(auto_now_add=True)
    risk = models.CharField(max_length=20)
    sebum = models.FloatField()
    pH = models.FloatField()
    hydration = models.FloatField()
    microbial_index = models.FloatField()

    def __str__(self):
        return f"{self.user.username} - {self.date} - {self.risk}"
