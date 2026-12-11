"""Grad-CAM for the project's PyTorch classifiers."""
from __future__ import annotations

import base64
import io

import numpy as np
import torch
from PIL import Image


def generate_gradcam(model, image: Image.Image, input_tensor: torch.Tensor, class_index=None):
    layer = getattr(model, "target_layer", None)
    if layer is None:
        # torchvision InceptionV3 is saved as a plain state_dict by notebook 06.
        layer = getattr(model, "Mixed_7c", None)
    if layer is None:
        raise ValueError("This model does not expose a Grad-CAM target layer.")
    activations = []
    gradients = []

    forward_handle = layer.register_forward_hook(lambda _m, _i, out: activations.append(out))
    backward_handle = layer.register_full_backward_hook(
        lambda _m, _gi, go: gradients.append(go[0])
    )
    try:
        model.eval()
        model.zero_grad(set_to_none=True)
        scores = model(input_tensor)
        if hasattr(scores, "logits"):
            scores = scores.logits
        if class_index is None:
            class_index = int(scores[0].argmax())
        scores[0, class_index].backward()
        feature_map = activations[-1].detach()
        gradient = gradients[-1].detach()
        weights = gradient.mean(dim=(-2, -1), keepdim=True)
        heat = torch.relu((weights * feature_map).sum(dim=1, keepdim=True))
        heat = torch.nn.functional.interpolate(
            heat, size=(image.height, image.width), mode="bilinear", align_corners=False
        )[0, 0]
        heat = heat / heat.max().clamp_min(1e-8)
        heat = heat.cpu().numpy()
        confidence = float(torch.softmax(scores, dim=1)[0, class_index].detach().cpu())
    finally:
        forward_handle.remove()
        backward_handle.remove()

    color = np.zeros((*heat.shape, 3), dtype=np.uint8)
    color[..., 0] = (255 * heat).astype(np.uint8)
    color[..., 1] = (255 * np.sqrt(heat) * 0.7).astype(np.uint8)
    color[..., 2] = (255 * (1 - heat) * 0.25).astype(np.uint8)
    base = np.asarray(image.convert("RGB"), dtype=np.float32)
    overlay = np.uint8(np.clip(base * 0.58 + color.astype(np.float32) * 0.42, 0, 255))
    buffer = io.BytesIO()
    Image.fromarray(overlay).save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return {
        "success": True,
        "predicted_index": int(class_index),
        "confidence": confidence,
        "overlay_base64": encoded,
        "heatmap_generated": True,
    }
