"""
DenseNet121 transfer learning model for Fruits CV Classification (PyTorch)
Two phase training: feature extraction then fine tuning (denseblock4)

Follows the same interface as the other model classes so it plugs
into train_models.py, evaluate_models.py and api.py.

Preprocessing: RGB images scaled to 0 to 1 and normalized with the ImageNet
mean and std. It is applied OUTSIDE the model (data pipeline in training,
preprocess_single_image() in the API). The model outputs logits, so the API
must apply softmax to get probabilities.
"""
import json
import sys
from pathlib import Path

import torch
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
from torch import nn
from torchvision.models import DenseNet121_Weights, densenet121

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))
from config import NUM_CLASSES, SAVED_MODELS_DIR, EVAL_OUTPUT_DIR, COMPARISON_FILE
from json_utils import read_json_any_encoding, write_json_utf8


def keep_frozen_batchnorm_in_eval(model):
    """Frozen BatchNorm layers must not update their running statistics"""
    for module in model.modules():
        if isinstance(module, nn.BatchNorm2d):
            parameters = list(module.parameters(recurse=False))
            if parameters and not any(p.requires_grad for p in parameters):
                module.eval()


class DenseNet121Model:
    """DenseNet121 with two phase transfer learning"""

    def __init__(self, num_classes=NUM_CLASSES):
        self.num_classes = num_classes
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.loss_function = nn.CrossEntropyLoss()
        self.best_path = SAVED_MODELS_DIR / "densenet121_best.pt"
        self.best_accuracy = -1.0
        self.model = None
        self.history_phase1 = None
        self.history_phase2 = None

    def build_model(self, trainable_base=False, pretrained=True):
        """Build DenseNet121 model with custom head (GAP, Dense 256, Dropout, output)"""
        weights = DenseNet121_Weights.IMAGENET1K_V1 if pretrained else None
        model = densenet121(weights=weights)
        for parameter in model.parameters():
            parameter.requires_grad = trainable_base

        # The new head is always trainable, the global average pooling is already inside DenseNet
        model.classifier = nn.Sequential(
            nn.Linear(model.classifier.in_features, 256),
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(256, self.num_classes),
        )
        self.model = model.to(self.device)
        return self.model

    def _run_epoch(self, loader, optimizer=None):
        """One pass over the data. Trains when an optimizer is given, otherwise evaluates"""
        training = optimizer is not None
        self.model.train(training)
        if training:
            keep_frozen_batchnorm_in_eval(self.model)
        total_loss, correct, seen = 0.0, 0, 0

        with torch.set_grad_enabled(training):
            for images, labels in loader:
                images, labels = images.to(self.device), labels.to(self.device)
                outputs = self.model(images)
                loss = self.loss_function(outputs, labels)
                if training:
                    optimizer.zero_grad()
                    loss.backward()
                    optimizer.step()
                total_loss += loss.item() * labels.size(0)
                correct += (outputs.argmax(1) == labels).sum().item()
                seen += labels.size(0)

        return total_loss / seen, correct / seen

    def _fit(self, train_ds, val_ds, learning_rate, epochs, stop_patience, lr_patience):
        """Train with early stopping, learning rate reduction and best checkpoint saving"""
        parameters = [p for p in self.model.parameters() if p.requires_grad]
        optimizer = torch.optim.Adam(parameters, lr=learning_rate)
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            optimizer, factor=0.5, patience=lr_patience, min_lr=1e-7
        )
        self.best_path.parent.mkdir(parents=True, exist_ok=True)

        history = {"loss": [], "accuracy": [], "val_loss": [], "val_accuracy": []}
        phase_best = -1.0
        epochs_waited = 0

        for epoch in range(1, epochs + 1):
            loss, accuracy = self._run_epoch(train_ds, optimizer)
            val_loss, val_accuracy = self._run_epoch(val_ds)
            scheduler.step(val_loss)

            history["loss"].append(loss)
            history["accuracy"].append(accuracy)
            history["val_loss"].append(val_loss)
            history["val_accuracy"].append(val_accuracy)
            print(f"Epoch {epoch}/{epochs} - loss {loss:.4f} - acc {accuracy:.4f} "
                  f"- val_loss {val_loss:.4f} - val_acc {val_accuracy:.4f}")

            # One best checkpoint for the whole training, so a later phase can never replace a better model
            if val_accuracy > self.best_accuracy:
                self.best_accuracy = val_accuracy
                torch.save(self.model.state_dict(), self.best_path)

            if val_accuracy > phase_best:
                phase_best = val_accuracy
                epochs_waited = 0
            else:
                epochs_waited += 1
                if epochs_waited >= stop_patience:
                    print(f"Early stopping at epoch {epoch}")
                    break

        # Go back to the best weights, like restore_best_weights
        if self.best_path.exists():
            self.load_model()
        return history

    def _save_history(self):
        EVAL_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        history_path = EVAL_OUTPUT_DIR / "densenet121_history.json"
        with open(history_path, 'w', encoding='utf-8') as f:
            json.dump({
                'phase1': self.history_phase1,
                'phase2': self.history_phase2
            }, f, indent=2)
        return history_path

    def _fine_tune_phase(self, train_ds, val_ds, epochs):
        """Unfreeze denseblock4 and train with a low learning rate"""
        for block in [self.model.features.denseblock4, self.model.features.norm5]:
            for parameter in block.parameters():
                parameter.requires_grad = True
        return self._fit(train_ds, val_ds, 1e-5, epochs, stop_patience=2, lr_patience=1)

    def train_model(self, train_ds, val_ds, epochs_phase1=8, epochs_phase2=5):
        """
        Two phase training:
        Phase 1: Feature extraction (base frozen)
        Phase 2: Fine tuning (denseblock4 unfrozen, low LR)
        """
        print("\n" + "=" * 70)
        print("PHASE 1: Feature Extraction (base frozen)")
        print("=" * 70)

        if self.model is None:
            self.build_model(trainable_base=False)

        self.best_accuracy = -1.0
        self.history_phase1 = self._fit(train_ds, val_ds, 1e-3, epochs_phase1, stop_patience=3, lr_patience=2)

        print("\n" + "=" * 70)
        print("PHASE 2: Fine Tuning (denseblock4 unfrozen)")
        print("=" * 70)

        self.history_phase2 = self._fine_tune_phase(train_ds, val_ds, epochs_phase2)

        history_path = self._save_history()
        print("\n[+] Training complete!")
        print(f"    Model saved: {self.best_path}")
        print(f"    History saved: {history_path}")

        return {'phase1': self.history_phase1, 'phase2': self.history_phase2}

    def fine_tune(self, train_ds, val_ds, epochs=5):
        """Run phase 2 only, on a model that is already trained or loaded"""
        if self.model is None:
            self.load_model()
        if self.best_accuracy < 0:
            self.best_accuracy = self._run_epoch(val_ds)[1]

        self.history_phase1 = self.history_phase1 or {}
        self.history_phase2 = self._fine_tune_phase(train_ds, val_ds, epochs)
        self._save_history()
        return {'phase1': self.history_phase1, 'phase2': self.history_phase2}

    def evaluate_model(self, test_ds):
        """Evaluate model on test set"""
        if self.model is None:
            raise ValueError("Model not built or trained yet")

        print("\n[*] Evaluating DenseNet121...")
        self.model.eval()
        total_loss, true_labels, predicted_labels = 0.0, [], []

        with torch.no_grad():
            for images, labels in test_ds:
                outputs = self.model(images.to(self.device))
                total_loss += self.loss_function(outputs, labels.to(self.device)).item() * labels.size(0)
                predicted_labels.extend(outputs.argmax(1).cpu().tolist())
                true_labels.extend(labels.tolist())

        precision, recall, f1, _ = precision_recall_fscore_support(
            true_labels, predicted_labels, average="macro", zero_division=0
        )
        metrics = {
            'test_loss': total_loss / len(true_labels),
            'test_accuracy': float(accuracy_score(true_labels, predicted_labels)),
            'precision_macro': float(precision),
            'recall_macro': float(recall),
            'f1_macro': float(f1),
        }
        print("[+] Evaluation complete!")
        print(f"    Test Loss: {metrics['test_loss']:.4f}")
        print(f"    Test Accuracy: {metrics['test_accuracy']:.4f}")
        return metrics

    def save_comparison_entry(self, val_ds, test_ds=None,
                              training_time_minutes=None, history=None):
        """
        Evaluate the BEST saved checkpoint and upsert a "densenet121" entry into
        saved_models/models_comparison.json, which /models serves to the frontend.
        Keys match the other entries: model_name, train_accuracy, val_accuracy,
        val_loss, training_time_minutes (+ test_accuracy / test_loss).
        """
        self.load_model()

        val_loss, val_acc = self._run_epoch(val_ds)
        entry = {
            'model_name': 'densenet121',
            'val_accuracy': float(val_acc),
            'val_loss': float(val_loss),
        }

        # Same convention as the other models: best epoch of the best phase.
        if history:
            all_val = (history['phase1'].get('val_accuracy', []) +
                       history['phase2'].get('val_accuracy', []))
            all_train = (history['phase1'].get('accuracy', []) +
                         history['phase2'].get('accuracy', []))
            if all_val:
                best_epoch = max(range(len(all_val)), key=lambda i: all_val[i])
                entry['best_epoch'] = best_epoch + 1
                if all_train:
                    entry['train_accuracy'] = float(all_train[best_epoch])

        if test_ds is not None:
            test_loss, test_acc = self._run_epoch(test_ds)
            entry['test_loss'] = float(test_loss)
            entry['test_accuracy'] = float(test_acc)

        if training_time_minutes is not None:
            entry['training_time_minutes'] = float(training_time_minutes)

        comparison = []
        if COMPARISON_FILE.exists():
            comparison = read_json_any_encoding(COMPARISON_FILE)
        comparison = [c for c in comparison if c.get('model_name') != 'densenet121']
        comparison.append(entry)
        write_json_utf8(COMPARISON_FILE, comparison)

        print(f"[+] DenseNet121 metrics saved to {COMPARISON_FILE}")
        return entry

    def get_target_layer(self):
        """Get target layer for GradCAM (a module, so hooks can be registered on it)"""
        return self.model.features.denseblock4

    def load_model(self, model_path=None):
        """Load the best saved weights"""
        model_path = model_path or self.best_path
        if self.model is None:
            self.build_model(pretrained=False)
        state = torch.load(model_path, map_location=self.device, weights_only=True)
        self.model.load_state_dict(state)
        self.model.eval()
        print(f"[+] Model loaded from {model_path}")
        return self.model
