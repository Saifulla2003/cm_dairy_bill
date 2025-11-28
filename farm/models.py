from django.db import models
from django.utils import timezone



class Customer(models.Model):
    customer_number = models.CharField(max_length=4, unique=True)
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15, unique=True)
    location = models.CharField(max_length=100)
    quantity_of_milk = models.FloatField()

    def __str__(self):
        return f"{self.customer_number} - {self.name}"


class DailyMilkAttendance(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    date = models.DateField(default=timezone.now)
    status = models.IntegerField(choices=[(1, 'Present'), (0, 'Absent')], default=1)

    def __str__(self):
        return f"{self.customer.name} - {self.date} - {self.status}"


from django.db import models
from django.utils import timezone
from decimal import Decimal


class Customer(models.Model):
    customer_number = models.CharField(max_length=4, unique=True)
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15, unique=True)
    location = models.CharField(max_length=100)
    quantity_of_milk = models.FloatField()  # litres per day

    def __str__(self):
        return f"{self.customer_number} - {self.name}"


class DailyMilkAttendance(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    date = models.DateField(default=timezone.now)
    status = models.IntegerField(choices=[(1, 'Present'), (0, 'Absent')], default=1)

    def __str__(self):
        return f"{self.customer.name} - {self.date} - {self.status}"


class Bill(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)

    period_start = models.DateField()
    period_end = models.DateField()

    total_days = models.IntegerField()
    total_liters = models.FloatField()
    rate_per_liter = models.FloatField(default=70)
    total_amount = models.FloatField()        

  
    previous_due = models.FloatField(default=0)
    previous_advance = models.FloatField(default=0)

    gross_amount = models.FloatField(default=0)

    amount_paid = models.FloatField(default=0)

    closing_due = models.FloatField(default=0)
    closing_advance = models.FloatField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def calculate(self):
      
        milk_amount = self.total_amount
        gross = milk_amount + self.previous_due - self.previous_advance
        self.gross_amount = gross

        if self.amount_paid < gross:
          
            self.closing_due = gross - self.amount_paid
            self.closing_advance = 0

        elif self.amount_paid > gross:
           
            self.closing_advance = self.amount_paid - gross
            self.closing_due = 0

        else:
         
            self.closing_due = 0
            self.closing_advance = 0

        return self

    def __str__(self):
        return f"Bill {self.customer.name} - {self.period_start} to {self.period_end}"


