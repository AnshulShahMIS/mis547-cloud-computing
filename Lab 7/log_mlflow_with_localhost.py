import mlflow

mlflow.set_tracking_uri("http://127.0.0.1:8080")
mlflow.set_experiment("check-localhost-connection")

with mlflow.start_run():
    mlflow.log_param("foo", 1)
    mlflow.log_metric("bar", 2)