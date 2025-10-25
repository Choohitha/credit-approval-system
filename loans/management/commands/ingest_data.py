from django.core.management.base import BaseCommand
from django.conf import settings
from loans.tasks import ingest_customer_data, ingest_loan_data
import os

class Command(BaseCommand):
    help = "Load customer_data.xlsx and loan_data.xlsx into the database"

    def handle(self, *args, **options):
        base_dir = settings.BASE_DIR
        customer_file = os.path.join(base_dir, "data", "customer_data.xlsx")
        loan_file = os.path.join(base_dir, "data", "loan_data.xlsx")

        self.stdout.write(self.style.WARNING("Starting data ingestion..."))
        res1 = ingest_customer_data(customer_file)
        self.stdout.write(self.style.SUCCESS(res1))
        res2 = ingest_loan_data(loan_file)
        self.stdout.write(self.style.SUCCESS(res2))
        self.stdout.write(self.style.SUCCESS("✅ All data loaded successfully!"))
