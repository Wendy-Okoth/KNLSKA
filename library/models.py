import uuid
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models.signals import post_save
from django.dispatch import receiver

class Book(models.Model):
    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    isbn = models.CharField(max_length=13)
    # This is the "Counterfeit Protector"
    unique_tag = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    is_available = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.title} - {self.unique_tag}"

class Loan(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    borrowed_date = models.DateTimeField(auto_now_add=True)
    due_date = models.DateTimeField()
    returned_date = models.DateTimeField(null=True, blank=True)
    fine_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    @property
    def is_overdue(self):
        return timezone.now() > self.due_date and not self.returned_date

class Membership(models.Model):
    TIER_CHOICES = [
        ('DAILY', 'Daily - KES 20'),
        ('WEEKLY', 'Weekly - KES 50'),
        ('MONTHLY', 'Monthly - KES 150'),
        ('BI-ANNUAL', 'Bi-Annual - KES 600'),
        ('YEARLY', 'Yearly - KES 1000'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    membership_type = models.CharField(max_length=12, choices=TIER_CHOICES, default='DAILY')
    start_date = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username} - {self.membership_type}"

    @property
    def days_remaining(self):
        """Calculates the number of days until the membership expires."""
        if self.expiry_date and self.is_active:
            now = timezone.now()
            if self.expiry_date > now:
                delta = self.expiry_date - now
                # We add 1 if there's a partial day left to be user-friendly
                return delta.days + (1 if delta.seconds > 0 else 0)
        return 0

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    status = models.CharField(max_length=10, default='PENDING') # PENDING or ACTIVE
    expiry_date = models.DateTimeField(null=True, blank=True)

    @property
    def days_left(self):
        if self.expiry_date and self.status == 'ACTIVE':
            remaining = self.expiry_date - timezone.now()
            return max(0, remaining.days)
        return 0

# This signal ensures every new user gets a Profile automatically
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)
