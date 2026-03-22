

from flask import Flask, render_template, request
import tensorflow as tf
import numpy as np
from PIL import Image
import os

app = Flask(__name__)

# Load trained model
model = tf.keras.models.load_model("civic_issue_model.h5")

# Class labels
classes = [
    "dead_animals",
    "garbage",
    "illegal_dumping",
    "pothole",
    "sewer",
    "streetlight",
    "waterlogging"
]


def predict_image(img_path):

    img = Image.open(img_path).resize((224,224))
    img = np.array(img)/255.0
    img = np.expand_dims(img, axis=0)

    prediction = model.predict(img)
    predicted_class = classes[np.argmax(prediction)]

    return predicted_class


@app.route("/", methods=["GET","POST"])
def index():

    result = None

    if request.method == "POST":

        file = request.files["image"]

        # Save image inside static folder
        path = os.path.join("static", file.filename)
        file.save(path)

        # Predict issue
        result = predict_image(path)

    return render_template("index.html", result=result)


if __name__ == "__main__":
    app.run(debug=True)