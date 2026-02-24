import uuid
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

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
    # Increased max_length to 12 to accommodate 'BI-ANNUAL'
    membership_type = models.CharField(max_length=12, choices=TIER_CHOICES, default='DAILY')
    start_date = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateTimeField()
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username} - {self.membership_type}"
