# ==============================
# GLOBAL CONFIG (PRODUCTION)
# ==============================

IMG_SIZE = 224
BATCH_SIZE = 32

EPOCHS_STAGE1 = 10
EPOCHS_STAGE2 = 15

LEARNING_RATE_STAGE1 = 1e-4
LEARNING_RATE_STAGE2 = 3e-5

DATASET_PATH = "dataset"
MODEL_PATH = "civic_issue_model.h5"

CONFIDENCE_THRESHOLD = 0.60

CATEGORIES = [
    "dead_animals",
    "garbage",
    "illegal_dumping",
    "pothole",
    "sewer",
    "streetlight",
    "waterlogging"
]