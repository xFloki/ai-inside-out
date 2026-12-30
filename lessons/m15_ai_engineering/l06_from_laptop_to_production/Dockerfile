FROM python:3.13-slim
WORKDIR /desk
COPY app.py prompt.txt ./
USER nobody
EXPOSE 8000
CMD ["python", "app.py"]
