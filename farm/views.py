from django.shortcuts import render

from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.db import transaction
from django.db.models import Q
from .forms import CustomerForm
from .models import Customer

def home(request):
    return render(request, "farm/home.html")





def add_customer(request):
 
    if request.method == "POST":
        form = CustomerForm(request.POST)
        if form.is_valid():

            with transaction.atomic():
                customer = form.save(commit=False)

               
                if not customer.customer_number:
                    last = Customer.objects.order_by('-id').first()
                    if last and last.customer_number.isdigit():
                        new_num = str(int(last.customer_number) + 1).zfill(4)
                    else:
                        new_num = "0001"
                    customer.customer_number = new_num

               
                customer.save()

            return redirect(reverse('view_customers'))

        else:
            print("Form invalid:", form.errors.as_json())  # Debugging

    else:
        form = CustomerForm()

    return render(request, "farm/addcustomer.html", {"form": form})


def view_customers(request):
 
    customers_list = Customer.objects.all().order_by('customer_number')
    query = request.GET.get('q')

    if query:
        customers_list = customers_list.filter(
            Q(name__icontains=query) |
            Q(customer_number__icontains=query) |
            Q(location__icontains=query) |
            Q(quantity_of_milk__icontains=query)
        )

    context = {
        'customers': customers_list
    }
    return render(request, "farm/view_customers.html", context)


def edit_customer(request, pk):
  
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == "POST":
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            return redirect(reverse('view_customers'))
        else:
            print("Form invalid:", form.errors.as_json())
    else:
       
        form = CustomerForm(instance=customer)

    return render(request, "farm/edit_customer.html", {"form": form, "customer": customer})


def delete_customer(request, pk):
  
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == "POST":
       
        customer.delete()
        return redirect(reverse('view_customers'))

  
    return render(request, "farm/delete_customer_confirm.html", {"customer": customer})



from datetime import date
import calendar

from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.db import transaction

from .models import Customer, DailyMilkAttendance


def customer_attendance(request, customer_id):
    customer = get_object_or_404(Customer, pk=customer_id)

    today = date.today()
    year = int(request.GET.get("year", today.year))
    month = int(request.GET.get("month", today.month))

  
    if request.method == "POST":
        day = int(request.POST.get("day"))
        target_date = date(year, month, day)

        
        if target_date <= today:
            with transaction.atomic():
                attendance, created = DailyMilkAttendance.objects.get_or_create(
                    customer=customer,
                    date=target_date,
                    defaults={"status": 1},  # default present, then toggle below
                )
              
                attendance.status = 0 if attendance.status == 1 else 1
                attendance.save()

        return redirect(
            reverse("customer_attendance", args=[customer.id])
            + f"?year={year}&month={month}"
        )

    
    if (year < today.year) or (year == today.year and month <= today.month):
        _, days_in_month = calendar.monthrange(year, month)
        for d in range(1, days_in_month + 1):
            current_date = date(year, month, d)
            if current_date > today:
                break
            DailyMilkAttendance.objects.get_or_create(
                customer=customer,
                date=current_date,
                defaults={"status": 1},  
            )

    
    cal = calendar.Calendar(firstweekday=6) 
    weeks = cal.monthdatescalendar(year, month)

    attendance_qs = DailyMilkAttendance.objects.filter(
        customer=customer,
        date__year=year,
        date__month=month,
    )
    attendance_map = {a.date: a.status for a in attendance_qs}

    grid = []
    for week in weeks:
        row = []
        for d in week:
            if d.month != month:
                row.append({"date": d, "in_month": False, "status": None})
            else:
                row.append({
                    "date": d,
                    "in_month": True,
                    "status": attendance_map.get(d), 
                })
        grid.append(row)

    
    all_days = [
        cell for week in grid for cell in week
        if cell["in_month"] and cell["date"] <= today
    ]

    total_days = len(all_days)
    present_days = sum(1 for c in all_days if c["status"] == 1)
    absent_days = sum(1 for c in all_days if c["status"] == 0)
    not_marked = total_days - present_days - absent_days  # should usually be 0 now

    price_per_litre = 0.07
    amount_till_today = present_days * float(customer.quantity_of_milk) * price_per_litre

    month_name = calendar.month_name[month]

    context = {
        "customer": customer,
        "grid": grid,
        "year": year,
        "month": month,
        "month_name": month_name,
        "total_days": total_days,
        "present_days": present_days,
        "absent_days": absent_days,
        "not_marked": not_marked,
        "amount_till_today": amount_till_today,
        "price_per_litre": price_per_litre,
        "today": today,
    }
    return render(request, "farm/customer_attendance.html", context)


from datetime import date, timedelta
from django.shortcuts import render, get_object_or_404, redirect
from .models import Customer, DailyMilkAttendance, Bill
from django.db import transaction


def generate_bill(request, customer_id):
    customer = get_object_or_404(Customer, id=customer_id)

   
    year = int(request.GET.get("year", date.today().year))
    month = int(request.GET.get("month", date.today().month))

    
    period_start = date(year, month, 1)
    next_month = (period_start.replace(day=28) + timedelta(days=4)).replace(day=1)
    period_end = next_month - timedelta(days=1)

    
    present_days = DailyMilkAttendance.objects.filter(
        customer=customer,
        date__year=year,
        date__month=month,
        status=1
    ).count()

    total_liters = present_days * customer.quantity_of_milk
    total_amount = total_liters * 70  # 70Rs per liter

   
    last_bill = Bill.objects.filter(customer=customer).first()

    previous_due = last_bill.closing_due if last_bill else 0
    previous_advance = last_bill.closing_advance if last_bill else 0

    context = {
        "customer": customer,
        "year": year, "month": month,
        "present_days": present_days,
        "total_liters": total_liters,
        "total_amount": total_amount,
        "previous_due": previous_due,
        "previous_advance": previous_advance,
    }

    if request.method == "POST":
        amount_paid = float(request.POST.get("amount_paid"))

        with transaction.atomic():
            bill = Bill.objects.create(
                customer=customer,
                period_start=period_start,
                period_end=period_end,

                total_days=present_days,
                total_liters=total_liters,
                rate_per_liter=70,
                total_amount=total_amount,

                previous_due=previous_due,
                previous_advance=previous_advance,
                amount_paid=amount_paid,
            )

            bill.calculate()
            bill.save()

        return redirect("view_bill", bill_id=bill.id)

    return render(request, "farm/generate_bill.html", context)
