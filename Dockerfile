# Start from a small Python image.
FROM python:3.12-slim
# Work inside /app in the box.
WORKDIR /app
# Install packages first, so Docker can reuse this step when only code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Copy the code in.
COPY . .
# Start the server.
CMD ["uvicorn", "server.main:app", "--host", "0.0.0.0", "--port", "8000"]