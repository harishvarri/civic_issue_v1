from flask import Flask, request, jsonify
from flask_cors import CORS
import numpy as np
from PIL import Image
import tensorflow as tf
import logging
from config import *
from supabase_client import supabase
from datetime import datetime
from complaints_api import register_complaints_api
import uuid
import os

app = Flask(__name__)
CORS(app)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load model
try:
    model = tf.keras.models.load_model(MODEL_PATH)
    logger.info("Model loaded successfully")
except Exception as e:
    logger.error(f"Failed to load model: {e}")
    model = None

# Register complaints API endpoints
register_complaints_api(app)

# Category to Department mapping
CATEGORY_TO_DEPARTMENT = {
    "dead_animals": "Sanitation Department",
    "garbage": "Sanitation Department",
    "illegal_dumping": "Sanitation Department",
    "pothole": "Road Department",
    "sewer": "Water Supply Department",
    "streetlight": "Electrical Department",
    "waterlogging": "Drainage Department"
}


def predict(img):
    """
    Predict civic issue category from image
    Returns all predictions with scores for better decision making
    
    Args:
        img: PIL Image object in RGB mode
      npm run dev -- --host  
    Returns:
        tuple: (predictions_list, top_prediction, confidence_score)
               predictions_list: list of dicts with category and confidence
               top_prediction: highest confidence category
               confidence_score: highest confidence value
    """
    img = img.resize((IMG_SIZE, IMG_SIZE))
    img = np.array(img) / 255.0
    img = np.expand_dims(img, axis=0)

    pred = model.predict(img, verbose=0)[0]
    
    # Get all predictions with scores
    predictions = []
    for idx, score in enumerate(pred):
        predictions.append({
            "category": CATEGORIES[idx],
            "confidence": float(score)
        })
    
    # Sort by confidence descending
    predictions.sort(key=lambda x: x["confidence"], reverse=True)
    
    top_pred = predictions[0]["category"]
    top_conf = float(predictions[0]["confidence"])

    return predictions, top_pred, top_conf


def upload_image_to_supabase(file, bucket_name="complaints"):
    """
    Upload file to Supabase storage bucket
    
    Args:
        file: File object from request.files
        bucket_name: Supabase bucket name
    
    Returns:
        str: Public URL of uploaded file or None if failed
    """
    try:
        # Generate unique filename
        file_ext = os.path.splitext(file.filename)[1] or ".jpg"
        unique_filename = f"{uuid.uuid4()}{file_ext}"
        
        # Read file content
        file.seek(0)
        file_content = file.read()
        
        # Upload to Supabase storage
        response = supabase.storage.from_(bucket_name).upload(
            path=unique_filename,
            file=file_content,
            file_options={"content-type": file.content_type or "image/jpeg"}
        )
        
        # Get public URL
        public_url = supabase.storage.from_(bucket_name).get_public_url(unique_filename)
        logger.info(f"Uploaded file to Supabase: {unique_filename}")
        return public_url
    
    except Exception as e:
        logger.error(f"Failed to upload to Supabase storage: {e}")
        return None


def get_department_from_category(category):
    """
    Map category to responsible department
    
    Args:
        category: Predicted category
    
    Returns:
        str: Department name
    """
    return CATEGORY_TO_DEPARTMENT.get(category, "General Department")


# Health check endpoint
@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint for load balancers"""
    return jsonify({
        "status": "ok",
        "model_loaded": model is not None
    }), 200


# Main prediction endpoint
@app.route("/api/upload", methods=["POST"])
def upload_image():
    """
    Upload complaint with image + voice classification
    
    Expected request:
        - Content-Type: multipart/form-data
        - Form fields:
            - image (required): complaint image
            - priority (optional): Low, Medium, High, Urgent
            - latitude (optional): location latitude
            - longitude (optional): location longitude
            - user_email (optional): submitter email
            - voice (optional): voice description
    
    Returns:
        JSON with category, confidence, department, status, and top3 if needed
    """
    try:
        # Validate model is loaded
        if model is None:
            logger.error("Model not loaded")
            return jsonify({
                "error": "Model not available",
                "status": "error"
            }), 503
        
        # Check if image file is present
        if "image" not in request.files:
            logger.warning("No image file in request")
            return jsonify({
                "error": "Missing 'image' file in request",
                "status": "error"
            }), 400
        
        file = request.files["image"]
        voice_file = request.files.get("voice")
        
        # Validate file name
        if file.filename == "":
            logger.warning("Empty filename")
            return jsonify({
                "error": "No file selected",
                "status": "error"
            }), 400
        
        # Process image
        try:
            img = Image.open(file).convert("RGB")
        except Exception as e:
            logger.error(f"Image processing failed: {e}")
            return jsonify({
                "error": "Invalid image file. Please upload a valid image (JPG, PNG, etc.)",
                "status": "error"
            }), 400
        
        # Get predictions from model
        predictions, top_category, top_confidence = predict(img)
        
        # Extract complaint details
        priority = request.form.get("priority", "Medium")
        latitude = request.form.get("latitude", "0")
        longitude = request.form.get("longitude", "0")
        user_email = request.form.get("user_email", "anonymous@civic.local")
        
        # Validate priority
        if priority not in ["Low", "Medium", "High", "Urgent"]:
            priority = "Medium"
        
        # Get department from category
        department = get_department_from_category(top_category)
        
        # Determine status based on confidence threshold (0.75)
        if top_confidence >= 0.75:
            status = "submitted"
            top3_predictions = None
        else:
            status = "needs_manual_review"
            # Return top 3 predictions for manual review
            top3_predictions = predictions[:3]
        
        logger.info(f"Prediction: {top_category} ({top_confidence:.2f}) | Department: {department} | Status: {status}")
        
        # Upload image to Supabase storage
        image_url = None
        try:
            file.seek(0)  # Reset file pointer
            image_url = upload_image_to_supabase(file, "complaints")
        except Exception as e:
            logger.warning(f"Image upload to storage failed: {e}")
        
        # Upload voice to Supabase storage if provided
        voice_url = None
        if voice_file and voice_file.filename != "":
            try:
                voice_url = upload_image_to_supabase(voice_file, "complaints")
            except Exception as e:
                logger.warning(f"Voice upload to storage failed: {e}")
        
        # Save to Supabase complaints table
        try:
            complaint_data = {
                "category": top_category,
                "confidence": round(top_confidence, 4),
                "department": department,
                "priority": priority,
                "latitude": float(latitude) if latitude != "0" else 0,
                "longitude": float(longitude) if longitude != "0" else 0,
                "user_email": user_email,
                "status": status,
                "image_url": image_url,
                "citizen_voice_url": voice_url,
                "created_at": datetime.utcnow().isoformat(),
            }
            
            # Insert into complaints table
            response = supabase.from_("complaints").insert([complaint_data]).execute()
            
            if response.data:
                complaint_id = response.data[0]["id"]
                
                # Build response
                response_data = {
                    "complaint_id": complaint_id,
                    "category": top_category,
                    "confidence": round(top_confidence, 4),
                    "department": department,
                    "status": status,
                    "message": "Complaint submitted successfully" if status == "submitted" else "Requires manual review"
                }
                
                # Add top 3 predictions if low confidence
                if top3_predictions:
                    response_data["top3"] = [
                        {"category": p["category"], "confidence": round(p["confidence"], 4)}
                        for p in top3_predictions
                    ]
                
                return jsonify(response_data), 200
            else:
                return jsonify({
                    "error": "Failed to save complaint",
                    "status": "error"
                }), 500
        
        except Exception as supabase_err:
            logger.error(f"Supabase insert error: {supabase_err}")
            # Still return prediction even if Supabase fails
            response_data = {
                "category": top_category,
                "confidence": round(top_confidence, 4),
                "department": department,
                "status": status,
                "warning": "Prediction successful but failed to save to database"
            }
            if top3_predictions:
                response_data["top3"] = [
                    {"category": p["category"], "confidence": round(p["confidence"], 4)}
                    for p in top3_predictions
                ]
            return jsonify(response_data), 200
    
    except Exception as e:
        logger.error(f"Unexpected error in upload_image: {e}", exc_info=True)
        return jsonify({
            "error": "Internal server error",
            "status": "error"
        }), 500


# Alternative endpoint (backward compatibility)
@app.route("/api/predict", methods=["POST"])
def predict_api():
    """Backward compatibility endpoint - delegates to main upload endpoint"""
    return upload_image()


# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({
        "error": "Endpoint not found",
        "status": "error",
        "available_endpoints": ["/api/upload", "/api/predict", "/api/health"]
    }), 404


@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({
        "error": "Method not allowed",
        "status": "error"
    }), 405


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)