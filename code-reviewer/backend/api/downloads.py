"""
Download endpoints: export a saved review as a PDF report or a Markdown file.

WHAT THIS FILE DOES:
Two small function-based API views that:
  1. Look up a Review (making sure it belongs to the requesting user).
  2. Convert it into a file (PDF via ReportLab, or plain .md text).
  3. Stream that file back as a download using Django's HttpResponse with a
     Content-Disposition header (this is what makes the browser show a
     "Save As" dialog instead of just displaying the raw text).
"""
from django.http import HttpResponse, Http404
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated

from review.models import Review


def _get_owned_review(request, pk):
    try:
        return Review.objects.get(pk=pk, user=request.user)
    except Review.DoesNotExist:
        raise Http404("Review not found.")


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def download_markdown(request, pk):
    """GET /api/history/<id>/download/markdown/ -> a downloadable .md file."""
    review = _get_owned_review(request, pk)

    content = (
        f"# Code Review Report\n\n"
        f"**Language:** {review.language}\n"
        f"**Date:** {review.created_at:%Y-%m-%d %H:%M}\n"
        f"**Overall Score:** {review.score}/10\n\n"
        f"## Original Code\n\n```{review.language}\n{review.original_code}\n```\n\n"
        f"{review.ai_response}\n"
    )

    response = HttpResponse(content, content_type="text/markdown")
    response["Content-Disposition"] = f'attachment; filename="review_{review.id}.md"'
    return response


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def download_pdf(request, pk):
    """GET /api/history/<id>/download/pdf/ -> a downloadable PDF report."""
    review = _get_owned_review(request, pk)

    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.pdfgen import canvas
    from reportlab.lib.utils import simpleSplit

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="review_{review.id}.pdf"'

    pdf = canvas.Canvas(response, pagesize=A4)
    width, height = A4
    margin = 2 * cm
    y = height - margin

    def write_line(text, font="Helvetica", size=10, leading=14):
        nonlocal y
        pdf.setFont(font, size)
        for line in simpleSplit(text, font, size, width - 2 * margin):
            if y < margin:
                pdf.showPage()
                y = height - margin
                pdf.setFont(font, size)
            pdf.drawString(margin, y, line)
            y -= leading

    write_line("AI Code Review Report", "Helvetica-Bold", 16, 22)
    write_line(f"Language: {review.language}    Score: {review.score}/10", "Helvetica", 11, 16)
    write_line(f"Date: {review.created_at:%Y-%m-%d %H:%M}", "Helvetica", 11, 20)

    write_line("Original Code:", "Helvetica-Bold", 12, 18)
    for line in review.original_code.splitlines():
        write_line(line, "Courier", 8, 11)

    write_line("", size=6, leading=10)
    write_line("AI Review:", "Helvetica-Bold", 12, 18)
    for line in review.ai_response.splitlines():
        write_line(line, "Helvetica", 9, 13)

    pdf.showPage()
    pdf.save()
    return response
