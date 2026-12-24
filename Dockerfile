FROM python:3.12-slim
WORKDIR /app
COPY . .
CMD ["python", "tools/evidence_check.py", "selftest"]
