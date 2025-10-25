from datetime import datetime
from decimal import Decimal
from .models import Customer, Loan


def calculate_approved_limit(monthly_salary):
    """Calculate approved limit: 36 * monthly_salary rounded to nearest lakh"""
    limit = 36 * monthly_salary
    # Round to nearest lakh (100000)
    return round(limit / 100000) * 100000


def calculate_monthly_installment(loan_amount, interest_rate, tenure):
    """Calculate EMI using compound interest formula"""
    if tenure == 0:
        return 0
    
    # Convert annual interest rate to monthly and decimal
    monthly_rate = (interest_rate / 12) / 100
    
    if monthly_rate == 0:
        return loan_amount / tenure
    
    # EMI = P * r * (1+r)^n / ((1+r)^n - 1)
    emi = loan_amount * monthly_rate * ((1 + monthly_rate) ** tenure) / (((1 + monthly_rate) ** tenure) - 1)
    return round(emi, 2)


def calculate_credit_score(customer):
    """Calculate credit score based on past loan history"""
    loans = Loan.objects.filter(customer=customer)
    
    if not loans.exists():
        return 100  # New customer gets default score
    
    # Component 1: Past loans paid on time (40 points)
    total_emis = sum(loan.tenure for loan in loans)
    paid_on_time = sum(loan.emis_paid_on_time for loan in loans)
    on_time_score = (paid_on_time / total_emis * 40) if total_emis > 0 else 0
    
    # Component 2: Number of loans taken (20 points - fewer is better)
    num_loans = loans.count()
    num_loans_score = max(0, 20 - (num_loans * 2))
    
    # Component 3: Loan activity in current year (20 points)
    current_year = datetime.now().year
    current_year_loans = loans.filter(start_date__year=current_year)
    current_activity_score = 20 if current_year_loans.count() > 0 else 10
    
    # Component 4: Loan approved volume (20 points)
    total_approved = sum(loan.loan_amount for loan in loans)
    if total_approved <= customer.approved_limit * 0.5:
        volume_score = 20
    elif total_approved <= customer.approved_limit:
        volume_score = 10
    else:
        volume_score = 0
    
    # Component 5: Check if current loans exceed approved limit
    current_loans = loans.filter(end_date__gte=datetime.now().date())
    current_loan_sum = sum(loan.loan_amount for loan in current_loans)
    
    if current_loan_sum > customer.approved_limit:
        return 0
    
    total_score = on_time_score + num_loans_score + current_activity_score + volume_score
    return min(100, max(0, round(total_score)))


def get_corrected_interest_rate(credit_score, requested_rate):
    """Get corrected interest rate based on credit score"""
    if credit_score > 50:
        return requested_rate  # Approve with requested rate
    elif credit_score > 30:
        return max(requested_rate, 12.0)
    elif credit_score > 10:
        return max(requested_rate, 16.0)
    else:
        return requested_rate  # Will be rejected anyway


def check_loan_eligibility(customer_id, loan_amount, interest_rate, tenure):
    """Check if customer is eligible for loan"""
    try:
        customer = Customer.objects.get(customer_id=customer_id)
    except Customer.DoesNotExist:
        return {
            'customer_id': customer_id,
            'approval': False,
            'interest_rate': interest_rate,
            'corrected_interest_rate': interest_rate,
            'tenure': tenure,
            'monthly_installment': 0
        }
    
    credit_score = calculate_credit_score(customer)
    
    # Rule 1: Credit score too low
    if credit_score <= 10:
        return {
            'customer_id': customer_id,
            'approval': False,
            'interest_rate': interest_rate,
            'corrected_interest_rate': interest_rate,
            'tenure': tenure,
            'monthly_installment': 0
        }
    
    # Get corrected interest rate
    corrected_rate = get_corrected_interest_rate(credit_score, interest_rate)
    
    # Calculate monthly installment with corrected rate
    monthly_installment = calculate_monthly_installment(loan_amount, corrected_rate, tenure)
    
    # Rule 2: Check if EMIs exceed 50% of monthly salary
    current_loans = Loan.objects.filter(
        customer=customer,
        end_date__gte=datetime.now().date()
    )
    current_emis = sum(loan.monthly_repayment for loan in current_loans)
    total_emis = current_emis + monthly_installment
    
    if total_emis > (customer.monthly_salary * 0.5):
        return {
            'customer_id': customer_id,
            'approval': False,
            'interest_rate': interest_rate,
            'corrected_interest_rate': corrected_rate,
            'tenure': tenure,
            'monthly_installment': monthly_installment
        }
    
    # Approve loan
    approval = True
    if credit_score > 50:
        approval = True
    elif credit_score > 30 and corrected_rate >= 12:
        approval = True
    elif credit_score > 10 and corrected_rate >= 16:
        approval = True
    else:
        approval = False
    
    return {
        'customer_id': customer_id,
        'approval': approval,
        'interest_rate': interest_rate,
        'corrected_interest_rate': corrected_rate,
        'tenure': tenure,
        'monthly_installment': monthly_installment
    }
