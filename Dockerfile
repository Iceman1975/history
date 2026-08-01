FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY lernhilfe.py db.py .
COPY content/ ./content/
COPY web/ ./web/

# content.js beim Bauen erzeugen. Audio wird NICHT im Image gerendert -
# das kostet Geld und gehört einmalig auf den Entwicklungsrechner.
RUN python lernhilfe.py web

EXPOSE 8000
CMD ["python", "lernhilfe.py", "serve", "--port", "8000"]
