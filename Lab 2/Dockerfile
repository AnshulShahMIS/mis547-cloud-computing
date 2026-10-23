FROM python:3.12-slim
WORKDIR /app 
COPY requirements.txt /app
RUN pip3 install -r requirements.txt
COPY . /app
EXPOSE 5001
ENTRYPOINT ["python3"]
CMD ["app.py"]