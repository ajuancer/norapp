from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.core.management.base import CommandError
from django.template.loader import render_to_string
from weasyprint import HTML

from norapp.billing.models import Receipt


class Command(BaseCommand):
    help = "Generates a PDF for a specific receipt to test rendering speed and output"

    def add_arguments(self, parser):
        parser.add_argument("pk", type=int, help="The primary key of the Receipt")

    def handle(self, *args, **options):
        pk = options["pk"]

        try:
            receipt = Receipt.objects.get(pk=pk)
        except Receipt.DoesNotExist as err:
            error_msg = "Receipt does not exist."
            raise CommandError(error_msg) from err

        self.stdout.write(f"Rendering PDF for receipt: {receipt.reference_number}...")

        context = {"receipt": receipt}
        html_string = render_to_string("billing/pdf/receipt_template.html", context)

        base_url = getattr(settings, "SITE_URL", "http://127.0.0.1:8000")

        html = HTML(string=html_string, base_url=base_url)
        pdf_file = html.write_pdf()

        filename = f"TEST_Receipt_{receipt.reference_number.replace('/', '_')}.pdf"

        op = Path(settings.BASE_DIR) / filename

        with op.open("wb") as f:
            f.write(pdf_file)

        self.stdout.write(self.style.SUCCESS(f"Successfully generated PDF: {op}"))
