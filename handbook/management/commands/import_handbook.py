import re
from pathlib import Path

from django.core.management.base import BaseCommand

from handbook.models import HandbookPage


class Command(BaseCommand):
    help = "Import DokuWiki handbook pages"


    def handle(self, *args, **options):

        handbook_root = HandbookPage.objects.get(title="Handbook")

        source_dir = Path(r"C:\dev\dokuwiki\data\pages\handbook")

        files = sorted(source_dir.glob("*.txt"))

        for file in files:

            title = (
                file.stem
                .replace("_", " ")
                .replace("-", " ")
                .title()
            )

            text = file.read_text(encoding="utf-8")

            # DokuWiki headings
            text = re.sub(
                r"======\s*(.*?)\s*======",
                r"<h1>\1</h1>",
                text
            )

            text = re.sub(
                r"=====\s*(.*?)\s*=====",
                r"<h2>\1</h2>",
                text
            )

            # Bold
            text = re.sub(
                r"\*\*(.*?)\*\*",
                r"<strong>\1</strong>",
                text
            )

            existing = handbook_root.get_children().filter(
                title=title
            ).first()

            if existing:
                self.stdout.write(
                    self.style.WARNING(
                        f"Skipping {title}"
                    )
                )
                continue

            page = HandbookPage(
                title=title,
                body=text,
            )

            handbook_root.add_child(instance=page)

            page.save_revision().publish()

            self.stdout.write(
                self.style.SUCCESS(
                    f"Imported {title}"
                )
            )