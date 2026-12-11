"""PyTorch classifiers used by the project notebooks and FastAPI service."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import torch
from torch import nn
from torch.nn import functional as F
from torchvision import models

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


class ConvBlock(nn.Sequential):
    def __init__(self, in_channels: int, out_channels: int, dropout: float = 0.0):
        layers: list[nn.Module] = [
            nn.Conv2d(in_channels, out_channels, 3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
        ]
        if dropout:
            layers.append(nn.Dropout2d(dropout))
        super().__init__(*layers)


class ChannelAttention(nn.Module):
    def __init__(self, channels: int, ratio: int = 8):
        super().__init__()
        hidden = max(channels // ratio, 4)
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.mlp = nn.Sequential(
            nn.Conv2d(channels, hidden, 1), nn.ReLU(inplace=True),
            nn.Conv2d(hidden, channels, 1), nn.Sigmoid(),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return x * self.mlp(self.pool(x))


class SpatialAttention(nn.Module):
    def __init__(self, kernel_size: int = 7):
        super().__init__()
        self.conv = nn.Conv2d(2, 1, kernel_size, padding=kernel_size // 2)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        average = x.mean(dim=1, keepdim=True)
        maximum = x.amax(dim=1, keepdim=True)
        return x * torch.sigmoid(self.conv(torch.cat((average, maximum), dim=1)))


class ResidualBlock(nn.Module):
    def __init__(self, in_channels: int, out_channels: int, stride: int = 1):
        super().__init__()
        self.conv1 = nn.Conv2d(in_channels, out_channels, 3, stride, 1, bias=False)
        self.bn1 = nn.BatchNorm2d(out_channels)
        self.conv2 = nn.Conv2d(out_channels, out_channels, 3, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(out_channels)
        self.se = ChannelAttention(out_channels)
        self.skip = (
            nn.Sequential(
                nn.Conv2d(in_channels, out_channels, 1, stride, bias=False),
                nn.BatchNorm2d(out_channels),
            )
            if stride != 1 or in_channels != out_channels else nn.Identity()
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        y = F.relu(self.bn1(self.conv1(x)), inplace=True)
        y = self.bn2(self.conv2(y))
        return F.relu(self.skip(x) + self.se(y), inplace=True)


class CustomCNN(nn.Module):
    def __init__(self, num_classes: int):
        super().__init__()
        blocks = []
        channels = 3
        for width in (32, 64, 128, 256):
            blocks.append(ConvBlock(channels, width))
            channels = width
        self.features = nn.Sequential(*blocks)
        self.classifier = nn.Sequential(nn.Dropout(0.4), nn.Linear(channels, num_classes))
        self.target_layer = self.features[-1][0]

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.classifier(F.adaptive_avg_pool2d(self.features(x), 1).flatten(1))


class ImprovedCustomCNN(nn.Module):
    def __init__(self, num_classes: int):
        super().__init__()
        blocks = []
        channels = 3
        for index, width in enumerate((32, 64, 128, 192, 256)):
            blocks.append(nn.Sequential(
                nn.Conv2d(channels, width, 3, padding=1, bias=False),
                nn.BatchNorm2d(width), nn.ReLU(inplace=True),
                nn.Conv2d(width, width, 3, padding=1, bias=False),
                nn.BatchNorm2d(width), nn.ReLU(inplace=True),
                nn.MaxPool2d(2), nn.Dropout2d(0.08 + index * 0.035),
            ))
            channels = width
        self.features = nn.Sequential(*blocks)
        self.classifier = nn.Sequential(
            nn.Linear(channels, 256), nn.ReLU(inplace=True), nn.Dropout(0.5),
            nn.Linear(256, num_classes),
        )
        self.target_layer = self.features[-1][4]

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.classifier(F.adaptive_avg_pool2d(self.features(x), 1).flatten(1))


class AttentionCNN(nn.Module):
    def __init__(self, num_classes: int):
        super().__init__()
        stages = []
        channels = 3
        for width in (32, 64, 128, 256):
            stages.append(nn.Sequential(
                nn.Conv2d(channels, width, 3, padding=1, bias=False),
                nn.BatchNorm2d(width), nn.ReLU(inplace=True),
                ChannelAttention(width), SpatialAttention(), nn.MaxPool2d(2),
            ))
            channels = width
        self.features = nn.Sequential(*stages)
        self.classifier = nn.Sequential(nn.Dropout(0.45), nn.Linear(channels, num_classes))
        self.target_layer = self.features[-1][4]

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.classifier(F.adaptive_avg_pool2d(self.features(x), 1).flatten(1))


class StrongCNN(nn.Module):
    def __init__(self, num_classes: int):
        super().__init__()
        self.stem = nn.Sequential(
            nn.Conv2d(3, 32, 3, padding=1, bias=False), nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
        )
        blocks = []
        channels = 32
        for width in (64, 128, 256):
            blocks.extend((ResidualBlock(channels, width, 2), ResidualBlock(width, width)))
            channels = width
        self.stages = nn.Sequential(*blocks)
        self.classifier = nn.Sequential(nn.Dropout(0.4), nn.Linear(channels, num_classes))
        self.target_layer = self.stages[-1].conv2

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.classifier(F.adaptive_avg_pool2d(self.stages(self.stem(x)), 1).flatten(1))


def build_torch_model(
    model_name: str, num_classes: int, *, pretrained: bool = False,
) -> nn.Module:
    """Build one classifier. Transfer models optionally start with ImageNet weights."""
    if model_name == "custom_cnn":
        return CustomCNN(num_classes)
    if model_name == "improved_custom_cnn":
        return ImprovedCustomCNN(num_classes)
    if model_name == "attention_cnn":
        return AttentionCNN(num_classes)
    if model_name == "strong_cnn":
        return StrongCNN(num_classes)
    if model_name == "vgg16":
        weights = models.VGG16_Weights.DEFAULT if pretrained else None
        model = models.vgg16(weights=weights)
        # Keep the full torchvision VGG16 (features -> avgpool -> classifier)
        # and replace only the last Linear layer. The convolutional part is
        # frozen for the head phase; the whole classifier stays trainable.
        for parameter in model.features.parameters():
            parameter.requires_grad = False
        model.classifier[6] = nn.Linear(model.classifier[6].in_features, num_classes)
        for parameter in model.classifier.parameters():
            parameter.requires_grad = False
        # block5_conv3 (a Conv2d, so a full backward hook works; the ReLU
        # modules in torchvision's VGG are inplace and break Grad-CAM hooks).
        model.target_layer = model.features[28]
        return model
    if model_name == "resnet101":
        weights = models.ResNet101_Weights.DEFAULT if pretrained else None
        model = models.resnet101(weights=weights)
        for parameter in model.parameters():
            parameter.requires_grad = False
        model.fc = nn.Linear(model.fc.in_features, num_classes)
        for parameter in model.fc.parameters():
            parameter.requires_grad = True
        model.target_layer = model.layer4[-1]
        return model
    if model_name == "densenet121":
        weights = models.DenseNet121_Weights.DEFAULT if pretrained else None
        model = models.densenet121(weights=weights)
        for parameter in model.parameters():
            parameter.requires_grad = False
        model.classifier = nn.Linear(model.classifier.in_features, num_classes)
        for parameter in model.classifier.parameters():
            parameter.requires_grad = True
        model.target_layer = model.features.norm5
        return model
    if model_name == "inception_v3":
        from member6_inceptionv3.inception_v3 import build_model
        return build_model(num_classes, pretrained=pretrained)
    raise ValueError(f"Unknown PyTorch model: {model_name}")


def set_fine_tune_layers(model_name: str, model: nn.Module) -> None:
    """Unfreeze only the final feature stage for a transfer-learning phase."""
    if model_name == "vgg16":
        # block5 = features[24], [26], [28] (the three convolutions)
        for name, parameter in model.features.named_parameters():
            parameter.requires_grad = name.split(".")[0] in {"24", "26", "28"}
    elif model_name == "resnet101":
        for parameter in model.layer4.parameters():
            parameter.requires_grad = True
    elif model_name == "densenet121":
        for parameter in model.features.denseblock4.parameters():
            parameter.requires_grad = True
        for parameter in model.features.norm5.parameters():
            parameter.requires_grad = True
    elif model_name == "inception_v3":
        for block_name in ("Mixed_7a", "Mixed_7b", "Mixed_7c"):
            for parameter in getattr(model, block_name).parameters():
                parameter.requires_grad = True


def checkpoint_payload(model_name: str, model: nn.Module, class_names: list[str]) -> dict:
    return {
        "model_name": model_name,
        "class_names": class_names,
        "state_dict": model.state_dict(),
    }


def load_torch_checkpoint(
    path: str | Path,
    device: Optional[torch.device] = None,
    class_names: Optional[list[str]] = None,
):
    device = device or torch.device("cpu")
    checkpoint = torch.load(path, map_location=device, weights_only=True)
    if isinstance(checkpoint, dict) and "state_dict" in checkpoint:
        model_name = checkpoint["model_name"]
        class_names = checkpoint.get("class_names", class_names or [])
        model = build_torch_model(model_name, len(class_names), pretrained=False)
        model.load_state_dict(checkpoint["state_dict"])
    else:
        model_name = "inception_v3"
        class_names = class_names or []
        if not class_names:
            raise ValueError("Class names are required to load a raw InceptionV3 state_dict.")
        model = build_torch_model(model_name, len(class_names), pretrained=False)
        model.load_state_dict(checkpoint)
    return model.to(device).eval(), model_name, class_names


__all__ = [
    "AttentionCNN", "ChannelAttention", "CustomCNN", "ImprovedCustomCNN",
    "SpatialAttention", "StrongCNN", "build_torch_model",
    "checkpoint_payload", "load_torch_checkpoint", "set_fine_tune_layers",
]
