# FruitVision AI

FruitVision AI is an end-to-end fruit image classification project. It combines a PyTorch training and evaluation pipeline, a FastAPI inference service, and a React + TypeScript web interface. The active workflow compares five CNN architectures, supports image prediction and Grad-CAM, and includes exploratory data analysis (EDA).

This repository is organized as a collaborative computer-vision project: the `member*` folders contain the model and data-pipeline implementations, while `backend/` provides the shared training, evaluation, and serving entry points.

## Contents

- [Project overview](#project-overview)
- [Dataset](#dataset)
- [Models](#models)
- [Repository structure](#repository-structure)
- [Requirements](#requirements)
- [Installation](#installation)
- [Run the application](#run-the-application)
- [Train models](#train-models)
- [Evaluate models](#evaluate-models)
- [Notebooks and EDA](#notebooks-and-eda)
- [API reference](#api-reference)
- [Configuration](#configuration)
- [Outputs and reproducibility](#outputs-and-reproducibility)
- [Troubleshooting](#troubleshooting)

## Project overview

Given an image, the application predicts which of nine supported fruit classes it contains. The backend loads trained PyTorch checkpoints and exposes prediction, model availability, evaluation comparison, EDA, and Grad-CAM endpoints. The frontend lets a user upload an image, choose an available model, and inspect its prediction and confidence.

The project also provides Jupyter notebooks for the dataset workflow, EDA, model experiments, evaluation, and Grad-CAM. Shared scripts in `backend/` make it possible to train and evaluate the model registry consistently from the command line.

The full Arabic project walkthrough and recorded results are in [FruitVision_AI_Project_Report.docx](FruitVision_AI_Project_Report.docx).

## Dataset

The current split manifest describes **4,050 images** across nine classes:

`abiu`, `acai`, `acerola`, `ackee`, `ambarella`, `apple`, `apricot`, `avocado`, and `banana`.

| Split | Images | Approximate share |
| --- | ---: | ---: |
| Train | 2,835 | 70% |
| Validation | 607 | 15% |
| Test | 608 | 15% |
| **Total** | **4,050** | **100%** |

The image files themselves are excluded from Git because they are large. Provide the dataset locally using the paths listed in `data/splits.json`. For example, a manifest entry such as `data/train/apple/train_11.jpg` is resolved relative to the project root, so that file must exist at `<project-root>/data/train/apple/train_11.jpg`.

Expected layout:

```text
data/
├── classname.txt
├── splits.json
├── train/<class>/*
├── val/<class>/*
└── test/<class>/*
```

The train, validation, and test sets are shared across models through `data/splits.json`. Keep the manifest and image files together; training and evaluation will fail if any referenced image is missing. The data loader applies training augmentation only to the training split and uses deterministic evaluation transforms for validation and test images.

## Models

The active model registry in `backend/config.py` contains five architectures:

| Model | Family | Description |
| --- | --- | --- |
| `custom_cnn` | CNN from scratch | Four convolutional stages with a compact classifier; the learning baseline. |
| `vgg16` | Transfer learning | ImageNet-pretrained VGG16 backbone and a project-specific classifier. |
| `resnet101` | Transfer learning | ImageNet-pretrained ResNet-101 backbone and a project-specific classifier. |
| `densenet121` | Transfer learning | ImageNet-pretrained DenseNet-121 backbone and a project-specific classifier. |
| `inception_v3` | Transfer learning | ImageNet-pretrained InceptionV3 with an auxiliary training head. |

All five are CNNs. `custom_cnn` is trained from random initialization as a compact educational baseline; the other four reuse ImageNet features. The three extra from-scratch variants (`improved_custom_cnn`, `attention_cnn`, and `strong_cnn`) remain available to historical notebooks/checkpoints but are not part of the default training/API menu. Transfer-learning models start with a frozen backbone, then selectively fine-tune later layers. DenseNet gets a longer fine-tuning phase and a higher learning rate for its new classifier. `--smoke` disables pretrained downloads and runs a one-batch, one-epoch pipeline check; its scores are not meaningful evaluation results.

The recorded checkpoint comparison is VGG16 89.47% accuracy / 89.29% macro-F1, InceptionV3 88.32% / 88.33%, ResNet101 80.10% / 79.89%, DenseNet121 67.60% / 67.42%, and the custom baseline 37.66% / 26.99%. These are historical scores for the saved checkpoints, not results from the revised DenseNet recipe. The dataset is balanced (315 training images per class), so class imbalance does not explain DenseNet's low score. Its confusion matrix instead shows substantial confusion between ackee and acerola, and weak recognition for apple and avocado. The previous shared schedule used only two fine-tuning epochs for a five-epoch run and gave the new DenseNet head the same small fine-tuning learning rate as its backbone; the revised schedule gives DenseNet at least three fine-tuning epochs and a separate higher head learning rate. Retrain and re-evaluate before claiming an improvement.

## Repository structure

```text
.
├── backend/
│   ├── app.py                 # FastAPI application
│   ├── config.py              # Shared paths and class/model configuration
│   ├── evaluate.py            # Checkpoint evaluation and comparison export
│   ├── gradcam.py              # Grad-CAM generation
│   ├── models.py               # Shared PyTorch model registry/checkpoint loader
│   └── train.py                # Shared training CLI
├── data/
│   ├── splits.json             # Shared train/validation/test image manifest
│   └── classname.txt           # Dataset class names
├── frontend/                   # React + TypeScript + Vite web client
├── member1_eda/                # Dataset inspection and preprocessing utilities
├── member2_custom_cnn/         # Custom CNN implementation
├── member3_resnet101/          # ResNet101 project implementation
├── member4_densenet121/        # DenseNet121 project implementation
├── member5_inceptionv3/        # InceptionV3 model and shared data loader
├── notebooks/                  # Ordered Jupyter project notebooks
├── outputs/
│   ├── eda/                     # EDA summaries and plots
│   ├── metrics/                # Evaluation metrics and comparison plots
│   └── models/                 # Trained checkpoints and class mappings
├── .env.example                # Example backend/training settings
└── requirements.txt            # Python dependencies
```

Generated checkpoints, plots, and metrics may be ignored by Git. Their presence on one machine does not mean they will be present after a fresh clone.

## Requirements

- Python 3.10 or newer is recommended.
- Node.js and npm are required for the frontend (use a Node version supported by the installed Vite release).
- PyTorch and torchvision must be installed in compatible versions. The versions listed in `requirements.txt` are the project baseline; for CUDA, install a PyTorch build that matches the local CUDA setup.
- A CUDA-capable GPU is optional. Training and inference can run on CPU, though transfer models may be slow.
- The dataset image files must be available locally as described above.

## Installation

Run these commands from the project root.

### 1. Create a Python environment

```powershell
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
source .venv/bin/activate
```

### 2. Install Python dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If you need GPU acceleration, install the appropriate PyTorch/torchvision wheels for your CUDA version by following the official PyTorch installation selector, then install any remaining packages from `requirements.txt`.

### 3. Install frontend dependencies

```bash
cd frontend
npm install
cd ..
```

### 4. Configure local environment (optional)

The default local addresses work without environment files. Vite reads `frontend/.env`; the Python backend reads environment variables from its process and does not automatically load the root `.env` file. Do not commit real secrets or machine-specific local settings.

## Run the application

Start the backend and frontend in separate terminals from the project root.

### Backend

```bash
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000 --reload
```

The API is available at `http://127.0.0.1:8000`. Interactive API documentation is at `http://127.0.0.1:8000/docs`.

### Frontend

```bash
cd frontend
npm run dev
```

Vite prints the local development URL, normally `http://localhost:5173`. Open it in a browser. The frontend calls the backend at `http://localhost:8000` by default.

The API reports model availability based on files named `outputs/models/<model_name>_best.pt`. Train at least one model before requesting predictions. The EDA page also needs the generated EDA summary and plots in `outputs/eda/`.

## Train models

From the project root, train all five active models:

```bash
python backend/train.py --models all --epochs 5 --batch-size 16
```

Train a single model:

```bash
python backend/train.py --models resnet101 --epochs 5 --batch-size 16
```

Train a selection:

```bash
python backend/train.py --models custom_cnn densenet121 inception_v3 --epochs 5
```

Choose the device explicitly when needed:

```bash
python backend/train.py --models custom_cnn --device cpu
python backend/train.py --models resnet101 --device cuda
```

Run a quick pipeline check without downloading ImageNet weights:

```bash
python backend/train.py --models custom_cnn --smoke
```

Training options:

| Option | Default | Meaning |
| --- | --- | --- |
| `--models` | `all` | One or more model names, or `all`. |
| `--epochs` | `5` | Head-training epochs; DenseNet also fine-tunes for at least this many epochs (minimum 3). |
| `--batch-size` | `16` | Number of images per batch. |
| `--device` | `auto` | `auto`, `cpu`, or `cuda`. |
| `--data-dir` | Project root | Root used to resolve manifest image paths. |
| `--splits` | `data/splits.json` | Train/validation/test manifest. |
| `--output-dir` | `outputs/models` | Where checkpoints and training summaries are saved. |
| `--smoke` | Off | One batch and one epoch, with pretrained weights disabled. |

Each model writes a best checkpoint (`<model>_best.pt`), a compatibility artifact (`<model>_best.pkl`), and a metrics JSON file. The command also writes `classes.json` and `comparison.json` in the model output directory. Despite the `.pkl` extension, the compatibility artifact is saved and loaded with PyTorch's `torch.save`/`torch.load` format; it is not a Python pickle export for another framework.

## Evaluate models

Evaluate all active `.pt` checkpoints against the test split. Archived model checkpoints are ignored:

```bash
python backend/evaluate.py --models all
```

Evaluate selected models or run a quick evaluation pass:

```bash
python backend/evaluate.py --models vgg16 inception_v3
python backend/evaluate.py --models custom_cnn --smoke
```

Evaluation writes per-model JSON metrics and these comparison artifacts to `outputs/metrics/`:

- `comparison.json` — metrics and confusion matrices.
- `comparison.csv` — tabular summary.
- `comparison.png` — accuracy and macro-F1 chart.

The evaluation script reports test accuracy, macro-F1, sample count, and average inference time per image. Checkpoint selection uses validation macro-F1; final test metrics are calculated only after the checkpoint is selected. Test scores describe the current checkpoints and dataset split; retraining, dependency versions, hardware, or different checkpoints can change them. Do not use smoke-run results as final model scores.

## Notebooks and EDA

The notebooks are numbered in their intended workflow order:

1. `01_dataset_and_eda.ipynb` — inspect the dataset and explore class/image statistics.
2. `02_custom_cnn.ipynb` — custom CNN experiment.
3. `03_vgg16.ipynb` — VGG16 transfer learning.
4. `04_resnet101.ipynb` — ResNet101 transfer learning.
5. `05_densenet121.ipynb` — DenseNet121 transfer learning.
6. `06_inception_v3.ipynb` — InceptionV3 transfer learning.
7. `07_evaluation_and_gradcam.ipynb` — model evaluation and Grad-CAM visualizations.

Start Jupyter from the project root so relative paths resolve correctly:

```bash
python -m jupyter notebook
```

EDA artifacts are stored in `outputs/eda/`. The backend serves the summary from `outputs/eda/eda_summary.json` and any available plots from `/eda-files/`.

## API reference

Base URL for local development: `http://127.0.0.1:8000`.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/` | API welcome message and endpoint list. |
| `GET` | `/health` | Health/status check. |
| `GET` | `/models` | Model availability, class names, and comparison data. |
| `GET` | `/compare` | Model comparison results when evaluation output exists. |
| `GET` | `/eda` | EDA summary and visualization URLs. |
| `GET` | `/eda-files/{filename}` | Serve generated EDA plots. |
| `POST` | `/predict` | Classify an uploaded image with a selected model. |
| `POST` | `/gradcam?model_name={name}` | Return a Grad-CAM overlay for an uploaded image. |

Prediction accepts multipart form data with:

- `file`: the image upload.
- `model_name`: one of the registered model names, such as `resnet101`.

Example using `curl`:

```bash
curl -X POST "http://127.0.0.1:8000/predict" \
  -F "file=@path/to/fruit.jpg" \
  -F "model_name=resnet101"
```

The prediction response includes the predicted class, confidence, and probabilities for all classes. Uploads are limited to 5 MB and validated as image files. Requests are rate-limited by the API.

## Configuration

| Variable | Used by | Default | Purpose |
| --- | --- | --- | --- |
| `CORS_ORIGINS` | Backend | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated browser origins allowed to call the API. |
| `VITE_API_URL` | Frontend | `http://localhost:8000` | Backend base URL embedded in the Vite client. |
| `FRUITS_NUM_CLASSES` | Backend configuration | Number of classes read from `data/classname.txt` | Optional cap on configured classes. The saved checkpoint class order should remain authoritative for the trained model. |
| `FRUITS_SMOKE_RUN` | Evaluation script | Off | Set to `1`, `true`, or `yes` to limit evaluation to one batch. |

For example, set a custom backend CORS origin in PowerShell before launching Uvicorn:

```powershell
$env:CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

The root `.env.example` is a reference template. The current app reads `CORS_ORIGINS`; Uvicorn host/port are supplied on the command line. Training options such as epochs and batch size are also supplied to `backend/train.py` as command-line arguments, so putting those sample values in `.env` alone does not override defaults.

## Outputs and reproducibility

Generated files are grouped by purpose:

- `outputs/models/` — PyTorch checkpoints and class mappings.
- `outputs/metrics/` — evaluation JSON, CSV, and chart outputs.
- `outputs/eda/` — EDA summary and visualization images.

Large image data and generated model/plot artifacts are excluded from Git. To reproduce a run on another machine, provide the same image dataset and `data/splits.json`, install compatible dependencies, and then run training and evaluation. Keep the class order consistent: predictions map model output indices to the names saved with the checkpoint or in `outputs/models/classes.json`.

## Troubleshooting

**The frontend cannot connect to the API**

- Confirm that Uvicorn is running on port 8000.
- Check `frontend/.env` and set `VITE_API_URL` to the API URL if you changed the port or host. Restart Vite after changing environment values.
- Check `CORS_ORIGINS` if the frontend uses a different origin.

**No models are available**

- Train one or more models and confirm that `outputs/models/<model_name>_best.pt` exists.
- Confirm the API is using this project directory and its `outputs/models/` folder.

**Training or evaluation cannot find images**

- Check that every path in `data/splits.json` exists relative to the project root.
- Confirm that the folder names match the class names in the split manifest.

**A pretrained model download fails**

- The transfer-learning training path needs access to the pretrained torchvision weights on its first run. Check network access or use `--smoke` to validate the pipeline without pretrained weights; smoke mode is not a substitute for full training.

**CUDA was requested but is unavailable**

- Install a PyTorch build compatible with the machine's CUDA setup, or use `--device cpu`.

## License and attribution

Add the license and dataset attribution required by the source dataset and course/project rules before redistributing this repository or its data. Model weights and dataset images may have separate terms from this code.
