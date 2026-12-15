"""Train, evaluate, package, and optionally upload XGBoost model.tar.gz to S3 (us-east-2)."""

from __future__ import annotations

import argparse
import math
import tarfile
from pathlib import Path

import boto3
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import accuracy_score, mean_squared_error, roc_auc_score
from sklearn.model_selection import train_test_split


def train_evaluate_package(data_path: Path, output_tar: Path) -> dict[str, float]:
    df = pd.read_csv(data_path, header=None)
    y = df.iloc[:, 0].values
    X = df.iloc[:, 1:].values

    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    dtrain = xgb.DMatrix(X_train, label=y_train)
    dval = xgb.DMatrix(X_val, label=y_val)

    params = {
        "objective": "reg:squarederror",
        "max_depth": 4,
        "eta": 0.08,
        "subsample": 0.85,
        "colsample_bytree": 0.85,
        "seed": 42,
    }
    booster = xgb.train(params, dtrain, num_boost_round=120)

    preds = booster.predict(dval)
    clipped = np.clip(preds, 0.05, 0.95)
    rmse = math.sqrt(mean_squared_error(y_val, clipped))
    auc = float(roc_auc_score(y_val, clipped))
    acc = float(accuracy_score(y_val, (clipped >= 0.5).astype(int)))

    metrics = {"rmse": round(rmse, 4), "roc_auc": round(auc, 4), "accuracy": round(acc, 4)}
    print(f"Validation metrics on synthetic split: {metrics}")

    model_file = output_tar.parent / "xgboost-model"
    booster.save_model(str(model_file))

    with tarfile.open(output_tar, "w:gz") as tar:
        tar.add(model_file, arcname="xgboost-model")

    model_file.unlink(missing_ok=True)
    print(f"Packaged model artifact at {output_tar}")
    return metrics


def upload_to_s3(tar_path: Path, bucket: str, region: str = "us-east-2") -> str:
    s3_key = "ml-artifacts/model.tar.gz"
    client = boto3.client("s3", region_name=region)
    client.upload_file(str(tar_path), bucket, s3_key)
    uri = f"s3://{bucket}/{s3_key}"
    print(f"Uploaded model artifact to {uri}")
    return uri


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("ml/synthetic_data.csv"))
    parser.add_argument("--output", type=Path, default=Path("ml/model.tar.gz"))
    parser.add_argument("--bucket", type=str, default="")
    parser.add_argument("--region", type=str, default="us-east-2")
    args = parser.parse_args()

    train_evaluate_package(args.data, args.output)
    if args.bucket:
        upload_to_s3(args.output, args.bucket, args.region)
