"""
CNN training and held-out test evaluation pipeline (MobileNetV2, Custom CNN, EfficientNetB0).
Independent of Django views; saves .keras artifacts, class mappings, and measured evaluation metrics.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable, Optional

import numpy as np
from PIL import Image, ImageOps
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

from ml_pipeline.dataset_utils import IMAGE_EXTS, inspect_dataset_directory
from ml_pipeline.preprocessing import preprocess_for_model


def _ensure_tf():
    import tensorflow as tf
    return tf


def load_split_arrays(
    dataset_root: str | Path,
    split: str,
    class_names: list[str],
    architecture: str,
    target_size: int = 224,
) -> tuple[np.ndarray, np.ndarray]:
    """Load and preprocess all images in a dataset split using the unified preprocessing pipeline."""
    root = Path(dataset_root) / split
    images: list[np.ndarray] = []
    labels: list[int] = []

    for idx, cls_name in enumerate(class_names):
        cls_dir = root / cls_name
        if not cls_dir.exists():
            continue
        for img_path in sorted(cls_dir.iterdir()):
            if not img_path.is_file() or img_path.suffix.lower() not in IMAGE_EXTS:
                continue
            with Image.open(img_path) as im:
                rgb = np.asarray(ImageOps.exif_transpose(im).convert("RGB"), dtype=np.uint8)
            processed = preprocess_for_model(rgb, architecture=architecture, target_size=target_size)
            images.append(processed)
            labels.append(idx)

    if not images:
        raise ValueError(f"No valid images loaded from {root}")

    return np.stack(images, axis=0).astype(np.float32), np.array(labels, dtype=np.int32)


def _build_augmentation_layer(tf):
    layers = tf.keras.layers
    return tf.keras.Sequential(
        [
            layers.RandomFlip("horizontal"),
            layers.RandomRotation(0.12),
            layers.RandomZoom(0.12),
            layers.RandomTranslation(0.08, 0.08),
            layers.RandomBrightness(0.12),
        ],
        name="fabric_augmentation",
    )


def build_model(
    architecture: str,
    num_classes: int,
    *,
    input_size: int = 224,
    learning_rate: float = 5e-4,
    fine_tune_backbone: bool = False,
):
    """Build MobileNetV2 transfer learning, EfficientNetB0, or Custom CNN classifier."""
    tf = _ensure_tf()
    layers = tf.keras.layers
    inputs = tf.keras.Input(shape=(input_size, input_size, 3), name="fabric_input")
    aug = _build_augmentation_layer(tf)(inputs)

    if architecture == "mobilenetv2":
        x = layers.Rescaling(1.0 / 127.5, offset=-1.0, name="mobilenet_rescale")(aug)
        backbone = tf.keras.applications.MobileNetV2(
            input_shape=(input_size, input_size, 3),
            include_top=False,
            weights="imagenet",
        )
        if fine_tune_backbone:
            backbone.trainable = True
            for layer in backbone.layers[:-20]:
                layer.trainable = False
            # Keep BatchNormalization layers frozen to prevent small-batch stat drift
            for layer in backbone.layers:
                if isinstance(layer, layers.BatchNormalization):
                    layer.trainable = False
        else:
            backbone.trainable = False
        x = backbone(x, training=False)
        x = layers.GlobalAveragePooling2D(name="gap")(x)
        x = layers.BatchNormalization()(x)
        x = layers.Dropout(0.45)(x)
        emb = layers.Dense(128, activation="relu", name="embedding_layer")(x)
        x = layers.Dropout(0.30)(emb)
        outputs = layers.Dense(num_classes, activation="softmax", name="predictions")(x)

    elif architecture == "efficientnetb0":
        backbone = tf.keras.applications.EfficientNetB0(
            input_shape=(input_size, input_size, 3),
            include_top=False,
            weights="imagenet",
        )
        if fine_tune_backbone:
            backbone.trainable = True
            for layer in backbone.layers[:-20]:
                layer.trainable = False
            for layer in backbone.layers:
                if isinstance(layer, layers.BatchNormalization):
                    layer.trainable = False
        else:
            backbone.trainable = False
        x = backbone(aug, training=False)
        x = layers.GlobalAveragePooling2D(name="gap")(x)
        x = layers.BatchNormalization()(x)
        x = layers.Dropout(0.45)(x)
        emb = layers.Dense(128, activation="relu", name="embedding_layer")(x)
        x = layers.Dropout(0.30)(emb)
        outputs = layers.Dense(num_classes, activation="softmax", name="predictions")(x)

    elif architecture == "custom_cnn":
        x = layers.Rescaling(1.0 / 255.0, name="cnn_rescale")(aug)
        for filters in (32, 64, 128, 192):
            x = layers.Conv2D(filters, (3, 3), padding="same", use_bias=False)(x)
            x = layers.BatchNormalization()(x)
            x = layers.Activation("relu")(x)
            x = layers.MaxPooling2D((2, 2))(x)
        x = layers.GlobalAveragePooling2D(name="gap")(x)
        x = layers.Dropout(0.35)(x)
        emb = layers.Dense(128, activation="relu", name="embedding_layer")(x)
        x = layers.Dropout(0.25)(emb)
        outputs = layers.Dense(num_classes, activation="softmax", name="predictions")(x)
    else:
        raise ValueError(f"Unsupported architecture '{architecture}'.")

    model = tf.keras.Model(inputs=inputs, outputs=outputs, name=f"texvision_{architecture}")
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=learning_rate),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def train_and_evaluate_model(
    dataset_root: str | Path,
    output_dir: str | Path,
    version_tag: str,
    *,
    architecture: str = "mobilenetv2",
    input_size: int = 224,
    epochs: int = 12,
    batch_size: int = 16,
    learning_rate: float = 5e-4,
    progress_callback: Optional[Callable[[int, dict[str, Any]], None]] = None,
) -> dict[str, Any]:
    """
    Validate dataset structure, train CNN with early stopping and LR scheduling,
    evaluate strictly on held-out test split, and persist model + metrics.
    """
    tf = _ensure_tf()
    inspection = inspect_dataset_directory(dataset_root, verify_images=True)
    if inspection["status"] != "ready":
        reasons = "; ".join(inspection["errors"] + inspection["warnings"])
        raise ValueError(f"Dataset is not ready for training ({inspection['status']}): {reasons}")

    class_names: list[str] = inspection["class_names"]
    num_classes = len(class_names)

    x_train, y_train = load_split_arrays(dataset_root, "train", class_names, architecture, input_size)
    x_val, y_val = load_split_arrays(dataset_root, "validation", class_names, architecture, input_size)
    x_test, y_test = load_split_arrays(dataset_root, "test", class_names, architecture, input_size)

    model = build_model(
        architecture=architecture,
        num_classes=num_classes,
        input_size=input_size,
        learning_rate=learning_rate,
        fine_tune_backbone=(len(x_train) >= 150),
    )

    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=5,
            restore_best_weights=True,
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=2,
            min_lr=1e-6,
        ),
    ]

    if progress_callback is not None:
        class _EpochBridge(tf.keras.callbacks.Callback):
            def on_epoch_end(self, epoch, logs=None):
                progress_callback(epoch + 1, {k: float(v) for k, v in (logs or {}).items()})

        callbacks.append(_EpochBridge())

    history_obj = model.fit(
        x_train,
        y_train,
        validation_data=(x_val, y_val),
        epochs=epochs,
        batch_size=batch_size,
        shuffle=True,
        callbacks=callbacks,
        verbose=2,
    )

    # Evaluate strictly on held-out test set
    test_probs = model.predict(x_test, batch_size=batch_size, verbose=0)
    y_pred = np.argmax(test_probs, axis=1)

    acc = float(accuracy_score(y_test, y_pred))
    prec_w, rec_w, f1_w, _ = precision_recall_fscore_support(y_test, y_pred, average="weighted", zero_division=0)
    prec_c, rec_c, f1_c, sup_c = precision_recall_fscore_support(
        y_test, y_pred, labels=list(range(num_classes)), average=None, zero_division=0
    )
    cm = confusion_matrix(y_test, y_pred, labels=list(range(num_classes))).tolist()

    per_class_metrics = {}
    for idx, cls_name in enumerate(class_names):
        per_class_metrics[cls_name] = {
            "precision": round(float(prec_c[idx]), 4),
            "recall": round(float(rec_c[idx]), 4),
            "f1_score": round(float(f1_c[idx]), 4),
            "support": int(sup_c[idx]),
        }

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    model_path = out_dir / f"{version_tag}.keras"
    classes_path = out_dir / f"{version_tag}_classes.json"
    metrics_path = out_dir / f"{version_tag}_metrics.json"

    model.save(model_path)
    classes_payload = {
        "version_tag": version_tag,
        "architecture": architecture,
        "input_size": input_size,
        "class_names": class_names,
    }
    classes_path.write_text(json.dumps(classes_payload, indent=2), encoding="utf-8")

    clean_history = {
        k: [round(float(v), 5) for v in vals]
        for k, vals in history_obj.history.items()
    }
    metrics_payload = {
        "version_tag": version_tag,
        "architecture": architecture,
        "test_accuracy": round(acc, 4),
        "test_precision": round(float(prec_w), 4),
        "test_recall": round(float(rec_w), 4),
        "test_f1": round(float(f1_w), 4),
        "confusion_matrix": cm,
        "per_class_metrics": per_class_metrics,
        "training_history": clean_history,
        "epochs_completed": len(clean_history.get("loss", [])),
        "dataset_splits": inspection["split_totals"],
    }
    metrics_path.write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")

    return {
        "model_file_path": str(model_path),
        "class_indices_path": str(classes_path),
        "metrics_file_path": str(metrics_path),
        "class_names": class_names,
        **metrics_payload,
    }
