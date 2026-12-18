"""Recommended training hyperparameter presets for supported CNN backbones."""

TRAINING_PRESETS = {
    "mobilenetv2": {
        "input_size": 224,
        "epochs": 16,
        "batch_size": 16,
        "learning_rate": 0.001,
        "description": "Transfer learning with frozen ImageNet MobileNetV2 features for small-to-medium textile datasets.",
    },
    "efficientnetb0": {
        "input_size": 224,
        "epochs": 16,
        "batch_size": 16,
        "learning_rate": 0.0005,
        "description": "Compound-scaled EfficientNetB0 transfer learning comparison backbone.",
    },
    "custom_cnn": {
        "input_size": 224,
        "epochs": 20,
        "batch_size": 16,
        "learning_rate": 0.001,
        "description": "Four-block custom convolutional baseline trained from scratch.",
    },
}
