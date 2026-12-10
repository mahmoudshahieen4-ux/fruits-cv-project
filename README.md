# Fruit Image Classification Using Transfer Learning

A comparative study of convolutional neural network architectures for multi-class fruit recognition, with an accompanying web application for inference and model interpretation.

---

## Abstract

This project investigates the classification of fruit images into nine categories using transfer learning. Four ImageNet-pretrained architectures (VGG16, ResNet101, DenseNet121, and InceptionV3) are adapted through a two-phase training protocol consisting of feature extraction followed by partial fine-tuning, and a lightweight custom convolutional network is included as a baseline. Model-specific input preprocessing is applied consistently across training, evaluation, and inference. The trained models are exposed through a FastAPI service that supports prediction, Gradient-weighted Class Activation Mapping (Grad-CAM) visualization, and exploratory data analysis, and are presented through a React-based web interface.

---

## 1. Objectives

1. Compare several pretrained convolutional architectures on a nine-class fruit classification task under an identical data split and training protocol.
2. Ensure that the preprocessing applied at inference time is identical to that applied during training, in order to avoid train-serve skew.
3. Provide interpretability of predictions through Grad-CAM.
4. Deliver the trained models through a documented REST API and a browser-based interface.

---

## 2. Dataset

The study uses a subset of a larger fruit image collection. Only the first nine classes in alphabetical order are retained:

| Index | Class     |
| ----- | --------- |
| 0     | abiu      |
| 1     | acai      |
| 2     | acerola   |
| 3     | ackee     |
| 4     | ambarella |
| 5     | apple     |
| 6     | apricot   |
| 7     | avocado   |
| 8     | banana    |

According to the index files in `data/`, the nine selected classes contain 400 training images and 50 validation images each, i.e. 4,050 images in total. The class list is defined in `backend/config.py` (`TARGET_CLASSES`) and mirrored in `backend/saved_models/classes.json`.

The image files themselves are excluded from version control (see `.gitignore`) and must be placed under `data/train/<class_name>/` before running the pipeline.

---

## 3. Methodology

### 3.1 Data Partitioning

All images found under `data/train/` for the nine target classes are pooled and re-partitioned by `backend/scripts/preprocessing.py` using stratified sampling with a fixed random seed (42):

| Partition  | Proportion |
| ---------- | ---------- |
| Training   | 70%        |
| Validation | 15%        |
| Test       | 15%        |

The resulting file lists are written to `backend/eval_output/splits.json`. Validation and test images are copied into `data/val/` and `data/test/`. Note that this procedure deletes any pre-existing `data/val/` and `data/test/` directories before regenerating them.

### 3.2 Input Pipeline and Preprocessing

Each image is decoded as a three-channel JPEG, resized to 160 x 160 pixels using bilinear interpolation (`tf.image.resize`), and then passed through the preprocessing function that corresponds to the pretrained backbone:

| Model                | Preprocessing function                                |
| -------------------- | ----------------------------------------------------- |
| VGG16                | `tf.keras.applications.vgg16.preprocess_input`        |
| ResNet101            | `tf.keras.applications.resnet.preprocess_input`       |
| DenseNet121          | `tf.keras.applications.densenet.preprocess_input`     |
| InceptionV3          | `tf.keras.applications.inception_v3.preprocess_input` |
| Custom CNN (baseline)| Rescaling to the interval [0, 1]                      |

Preprocessing is applied outside the saved model. The same function (`get_preprocessing_function`) and the same resizing operation are used by the training pipeline (`create_dataloaders`), the evaluation scripts, the prediction endpoint, and the Grad-CAM endpoint, so that no discrepancy exists between training and inference inputs.

### 3.3 Model Architectures

All transfer-learning models share the same design: an ImageNet-pretrained convolutional base without its classification layers, followed by a global average pooling layer, dropout, and a softmax output layer over nine classes. For VGG16, an additional fully connected layer with 256 units and ReLU activation precedes the dropout layer. The custom CNN is composed of four convolution, batch normalization, ReLU, and max-pooling blocks followed by global average pooling, dropout, and a softmax layer, and serves as a non-pretrained baseline.

### 3.4 Training Protocol

Transfer-learning models are trained in two phases:

| Setting                | Phase 1: feature extraction | Phase 2: fine-tuning               |
| ---------------------- | --------------------------- | ---------------------------------- |
| Backbone               | Frozen                      | Upper layers unfrozen              |
| Optimizer              | Adam                        | Adam                               |
| Learning rate          | 1e-3                        | 1e-5                               |
| Maximum epochs         | 8                           | 5                                  |
| Loss                   | Sparse categorical cross-entropy | Sparse categorical cross-entropy |

For VGG16 the unfrozen layers in Phase 2 are those of the fifth convolutional block (`block5_*`). Common settings are a batch size of 16, an input size of 160 x 160, and a random seed of 42. Early stopping and learning-rate reduction on plateau are used in both phases, and the checkpoint with the highest validation accuracy is retained. No data augmentation is applied to the transfer-learning models in the current pipeline.

### 3.5 Interpretability

Grad-CAM (Selvaraju et al., 2017) is implemented in `backend/gradcam.py`. For models whose convolutional base is nested within the top-level model (for example VGG16), the gradient is computed with respect to the last convolutional layer of the base (`block5_conv3` for VGG16), and the resulting heatmap is overlaid on the input image.

---

## 4. Results

The table below reports the validation results currently stored in `backend/saved_models/models_comparison.json`.

| Model        | Best epoch | Training accuracy | Validation accuracy | Validation loss | Training time (min) |
| ------------ | ---------- | ----------------- | ------------------- | --------------- | ------------------- |
| ResNet101    | 7          | 0.9569            | 0.9333              | 0.2609          | 41.0                |
| DenseNet121  | 3          | 0.8928            | 0.9000              | 0.3148          | 12.2                |
| VGG16        | -          | -                 | -                   | -               | -                   |
| InceptionV3  | -          | -                 | -                   | -               | -                   |

Results for VGG16 and InceptionV3 are not yet included in the comparison file; they are written automatically to it after training (VGG16) or evaluation. Held-out test-set metrics (accuracy, macro precision, recall and F1-score, and confusion matrices) are produced by `backend/scripts/evaluate_models.py` and stored in `backend/eval_output/`.

---

## 5. System Architecture

The system consists of three layers:

1. **Training and evaluation scripts** (`backend/scripts/`), which prepare the data, train the models, and compute evaluation metrics.
2. **REST API** (`backend/api.py`), implemented with FastAPI and TensorFlow, which loads the saved models and serves predictions.
3. **Web interface** (`frontend/`), implemented with React, TypeScript, Vite, and Tailwind CSS.

### 5.1 API Endpoints

| Method | Path        | Description                                                       |
| ------ | ----------- | ----------------------------------------------------------------- |
| GET    | `/`         | API metadata and list of endpoints                                |
| GET    | `/health`   | Service status, trained models, and number of loaded classes      |
| GET    | `/eda`      | Dataset statistics and links to exploratory visualizations        |
| GET    | `/models`   | Available models with architecture information and availability   |
| GET    | `/compare`  | Comparison of model metrics                                       |
| POST   | `/predict`  | Class prediction and per-class probabilities for an uploaded image (query parameter `model_name`) |
| POST   | `/gradcam`  | Prediction together with a Grad-CAM overlay (query parameter `model_name`) |

Uploaded files are validated for type and size (maximum 5 MB by default), and the prediction and Grad-CAM endpoints are rate limited. Interactive documentation is available at `/docs` when the server is running.

### 5.2 Web Interface

The interface is organized into three views: a live classifier for uploading images and inspecting predictions, an exploratory data analysis view, and a model comparison view.

---

## 6. Repository Structure

```
fruits-cv-project/
|-- backend/
|   |-- api.py                   FastAPI application
|   |-- config.py                Paths, image size, split ratios, class list
|   |-- gradcam.py               Grad-CAM implementation
|   |-- json_utils.py            JSON read/write helpers
|   |-- models/                  Model definitions (VGG16, ResNet101, DenseNet121,
|   |                            InceptionV3, custom CNN, improved custom CNN)
|   |-- scripts/
|   |   |-- check_dataset.py     Dataset integrity check
|   |   |-- eda.py               Exploratory data analysis
|   |   |-- preprocessing.py     Splitting, input pipeline, inference preprocessing
|   |   |-- train_models.py      Training entry point
|   |   |-- evaluate_models.py   Test-set evaluation
|   |   `-- simple_evaluate.py   Lightweight evaluation
|   |-- saved_models/            Trained weights (not tracked), class map, comparison file
|   |-- tests/                   API tests
|   `-- requirements.txt
|-- frontend/                    React + TypeScript web application
|-- data/                        Dataset index files and image directories
|-- run.ps1                      Convenience script (Windows PowerShell)
`-- README.md
```

---

## 7. Installation and Usage

### 7.1 Requirements

- Python 3.10 or later
- Node.js 18 or later
- TensorFlow 2.20 or later (installed through `backend/requirements.txt`)

### 7.2 Environment Setup

```powershell
python -m venv backend\.venv
.\backend\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

On Linux or macOS, activate the environment with `source backend/.venv/bin/activate`.

### 7.3 Data Preparation

Place the images under `data/train/<class_name>/`, then run:

```
python backend/scripts/check_dataset.py
python backend/scripts/preprocessing.py
python backend/scripts/eda.py
```

### 7.4 Training

```
python backend/scripts/train_models.py --models vgg16
python backend/scripts/train_models.py --models resnet101 densenet121 inception_v3
python backend/scripts/train_models.py            # all models
```

Trained weights are saved as `backend/saved_models/<model_name>_best.keras`, and training histories are saved to `backend/eval_output/`.

### 7.5 Evaluation

```
python backend/scripts/evaluate_models.py --models vgg16 resnet101
```

### 7.6 Running the Application

Backend:

```
uvicorn backend.api:app --host 0.0.0.0 --port 8000
```

Frontend:

```
cd frontend
npm install
npm run dev
```

The API is served at `http://localhost:8000` (documentation at `/docs`) and the web interface at `http://localhost:5173`. Environment variables are documented in `.env.example` and `backend/.env.example`.

---

## 8. Reproducibility

- A fixed random seed (42) is used for the data split.
- The split is persisted in `backend/eval_output/splits.json` and reused by all models, ensuring that every architecture is evaluated on identical partitions.
- Preprocessing functions are selected by model name through a single function shared by training and inference.

---

## 9. Limitations

- The dataset is restricted to nine classes and approximately 4,050 images; conclusions may not generalize to the full set of fruit categories or to images captured under different conditions.
- No data augmentation is applied to the transfer-learning models, which may contribute to the gap between training and validation accuracy.
- Reported comparison metrics are currently available only for ResNet101 and DenseNet121; the comparison of all architectures is incomplete until VGG16 and InceptionV3 have been trained and evaluated under the same split.
- Hyperparameters were not tuned systematically, and each configuration was trained once; no confidence intervals or repeated runs are reported.
- The data partitioning script removes existing `data/val/` and `data/test/` directories and only considers files with the `.jpg` extension.

---

## 10. Future Work

- Incorporate data augmentation and evaluate its effect across architectures.
- Report test-set metrics with repeated runs or cross-validation.
- Extend the study to additional classes of the original collection.
- Investigate model compression for deployment in resource-constrained environments.

---

## 11. References

1. K. Simonyan and A. Zisserman, "Very Deep Convolutional Networks for Large-Scale Image Recognition," arXiv:1409.1556, 2014.
2. K. He, X. Zhang, S. Ren, and J. Sun, "Deep Residual Learning for Image Recognition," in Proc. IEEE CVPR, 2016.
3. G. Huang, Z. Liu, L. van der Maaten, and K. Q. Weinberger, "Densely Connected Convolutional Networks," in Proc. IEEE CVPR, 2017.
4. C. Szegedy, V. Vanhoucke, S. Ioffe, J. Shlens, and Z. Wojna, "Rethinking the Inception Architecture for Computer Vision," in Proc. IEEE CVPR, 2016.
5. R. R. Selvaraju et al., "Grad-CAM: Visual Explanations from Deep Networks via Gradient-Based Localization," in Proc. IEEE ICCV, 2017.
