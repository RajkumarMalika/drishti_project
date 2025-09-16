# This file defines how our database models are converted to JSON.
from rest_framework import serializers
from .models import TacticalUnit, Threat

class TacticalUnitSerializer(serializers.ModelSerializer):
    class Meta:
        model = TacticalUnit
        fields = '__all__'

class ThreatSerializer(serializers.ModelSerializer):
    class Meta:
        model = Threat
        fields = '__all__'
