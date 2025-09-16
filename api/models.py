from django.db import models

# Create your models here.
class TacticalUnit(models.Model):
    UNIT_TYPE_CHOICES = [
        ('SOLDIER', 'Soldier'),
        ('MEDIC', 'Medic'),
        ('LEAD', 'Team Lead'),
        ('DRONE', 'Drone'),
        ('VEHICLE', 'Vehicle'),
    ]
    STATUS_CHOICES = [
        ('OPERATIONAL', 'Operational'),
        ('SUPPRESSED', 'Suppressed'),
        ('WOUNDED', 'Wounded'),
    ]

    unit_id = models.CharField(max_length=50, unique=True, help_text="e.g., S1, S2, Drone-Alpha")
    unit_type = models.CharField(max_length=10, choices=UNIT_TYPE_CHOICES, default='SOLDIER')
    latitude = models.FloatField(default=28.6139)  # Default to Delhi
    longitude = models.FloatField(default=77.2090)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='OPERATIONAL')
    last_updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.unit_id} ({self.get_unit_type_display()})"

class Threat(models.Model):
    THREAT_TYPE_CHOICES = [
        ('INFANTRY', 'Enemy Infantry'),
        ('VEHICLE', 'Enemy Vehicle'),
        ('SNIPER', 'Sniper'),
        ('IED_ZONE', 'Potential IED Zone'),
        ('UNKNOWN', 'Unknown'),
    ]
    CONFIDENCE_CHOICES = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
        ('CONFIRMED', 'Confirmed'),
    ]
    
    threat_type = models.CharField(max_length=15, choices=THREAT_TYPE_CHOICES, default='UNKNOWN')
    latitude = models.FloatField()
    longitude = models.FloatField()
    radius = models.IntegerField(default=0, help_text="Radius of threat area in meters, 0 for point threats")
    confidence = models.CharField(max_length=15, choices=CONFIDENCE_CHOICES, default='LOW')
    timestamp = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.get_threat_type_display()} at ({self.latitude}, {self.longitude})"