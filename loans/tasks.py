from .models import Customer, Loan
import pandas as pd
import logging

logger = logging.getLogger(__name__)

def ingest_customer_data(file_path):
    """Load customer data from Excel into the database"""
    try:
        df = pd.read_excel(file_path)
        for _, row in df.iterrows():
            Customer.objects.update_or_create(
                customer_id=row["Customer ID"],
                defaults={
                    "first_name": row["First Name"],
                    "last_name": row["Last Name"],
                    "age": row["Age"],
                    "phone_number": int(row["Phone Number"]),
                    "monthly_salary": row["Monthly Salary"],
                    "approved_limit": row["Approved Limit"],
                    "current_debt": 0,
                },
            )
        return f"Customer data successfully loaded: {len(df)} records."
    except Exception as e:
        logger.error(f"Customer ingestion failed: {str(e)}")
        raise


def ingest_loan_data(file_path):
    """Load loan data from Excel into the database"""
    try:
        df = pd.read_excel(file_path)
        for _, row in df.iterrows():
            try:
                customer = Customer.objects.get(customer_id=row["Customer ID"])
                Loan.objects.update_or_create(
                    loan_id=row["Loan ID"],
                    defaults={
                        "customer": customer,
                        "loan_amount": row["Loan Amount"],
                        "tenure": row["Tenure"],
                        "interest_rate": row["Interest Rate"],
                        "monthly_repayment": row["Monthly payment"],
                        "emis_paid_on_time": row["EMIs paid on Time"],
                        "start_date": row["Date of Approval"],
                        "end_date": row["End Date"],
                    },
                )
            except Customer.DoesNotExist:
                logger.warning(f"Customer {row['Customer ID']} not found — skipping loan {row['Loan ID']}")
                continue
        return f"Loan data successfully loaded: {len(df)} records."
    except Exception as e:
        logger.error(f"Loan ingestion failed: {str(e)}")
        raise
