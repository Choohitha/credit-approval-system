from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from datetime import datetime, timedelta
from .models import Customer, Loan
from .serializers import (
    CustomerRegistrationSerializer,
    CustomerResponseSerializer,
    LoanEligibilitySerializer,
    LoanEligibilityResponseSerializer,
    CreateLoanSerializer,
    CreateLoanResponseSerializer,
    LoanDetailSerializer,
    LoanListSerializer
)
from .utils import (
    calculate_approved_limit,
    check_loan_eligibility,
    calculate_monthly_installment
)


@api_view(['POST'])
def register_customer(request):
    """Register a new customer"""
    serializer = CustomerRegistrationSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    data = serializer.validated_data
    approved_limit = calculate_approved_limit(data['monthly_income'])
    
    customer = Customer.objects.create(
        first_name=data['first_name'],
        last_name=data['last_name'],
        age=data['age'],
        phone_number=data['phone_number'],
        monthly_salary=data['monthly_income'],
        approved_limit=approved_limit,
        current_debt=0
    )
    
    response_serializer = CustomerResponseSerializer(customer)
    return Response(response_serializer.data, status=status.HTTP_201_CREATED)


@api_view(['POST'])
def check_eligibility(request):
    """Check loan eligibility for a customer"""
    serializer = LoanEligibilitySerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    data = serializer.validated_data
    eligibility = check_loan_eligibility(
        data['customer_id'],
        data['loan_amount'],
        data['interest_rate'],
        data['tenure']
    )
    
    response_serializer = LoanEligibilityResponseSerializer(eligibility)
    return Response(response_serializer.data, status=status.HTTP_200_OK)


@api_view(['POST'])
def create_loan(request):
    """Create a new loan if eligible"""
    serializer = CreateLoanSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    data = serializer.validated_data
    
    # Check eligibility first
    eligibility = check_loan_eligibility(
        data['customer_id'],
        data['loan_amount'],
        data['interest_rate'],
        data['tenure']
    )
    
    if not eligibility['approval']:
        response_data = {
            'loan_id': None,
            'customer_id': data['customer_id'],
            'loan_approved': False,
            'message': 'Loan not approved based on credit score and eligibility criteria',
            'monthly_installment': 0
        }
        return Response(response_data, status=status.HTTP_200_OK)
    
    try:
        customer = Customer.objects.get(customer_id=data['customer_id'])
    except Customer.DoesNotExist:
        return Response(
            {'error': 'Customer not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Use corrected interest rate
    corrected_rate = eligibility['corrected_interest_rate']
    monthly_installment = calculate_monthly_installment(
        data['loan_amount'],
        corrected_rate,
        data['tenure']
    )
    
    # Create loan
    start_date = datetime.now().date()
    end_date = start_date + timedelta(days=30 * data['tenure'])
    
    loan = Loan.objects.create(
        customer=customer,
        loan_amount=data['loan_amount'],
        tenure=data['tenure'],
        interest_rate=corrected_rate,
        monthly_repayment=monthly_installment,
        emis_paid_on_time=0,
        start_date=start_date,
        end_date=end_date
    )
    
    # Update customer's current debt
    customer.current_debt += data['loan_amount']
    customer.save()
    
    response_data = {
        'loan_id': loan.loan_id,
        'customer_id': data['customer_id'],
        'loan_approved': True,
        'message': 'Loan approved successfully',
        'monthly_installment': monthly_installment
    }
    
    return Response(response_data, status=status.HTTP_201_CREATED)


@api_view(['GET'])
def view_loan(request, loan_id):
    """View details of a specific loan"""
    try:
        loan = Loan.objects.select_related('customer').get(loan_id=loan_id)
    except Loan.DoesNotExist:
        return Response(
            {'error': 'Loan not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    serializer = LoanDetailSerializer(loan)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
def view_loans_by_customer(request, customer_id):
    """View all current loans for a customer"""
    try:
        customer = Customer.objects.get(customer_id=customer_id)
    except Customer.DoesNotExist:
        return Response(
            {'error': 'Customer not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Get current loans (not yet ended)
    current_loans = Loan.objects.filter(
        customer=customer,
        end_date__gte=datetime.now().date()
    )
    
    serializer = LoanListSerializer(current_loans, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)
