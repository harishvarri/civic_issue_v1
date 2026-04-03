"""
Complaints API endpoints with Supabase integration
"""
from flask import request, jsonify
from supabase_client import supabase
from functools import wraps
import logging

logger = logging.getLogger(__name__)

VALID_STATUSES = ['submitted', 'assigned', 'in_progress', 'waiting_approval', 'resolved', 'rejected']
VALID_DEPARTMENTS = [
    'Road Department',
    'Sanitation Department',
    'Drainage Department',
    'Electrical Department',
    'Water Supply Department',
    'Infrastructure Department',
    'Urban Planning Department'
]

def register_complaints_api(app):
    """Register complaints API routes"""
    
    def get_auth_user():
        """Extract user from request headers (Bearer token)"""
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return None
        return {'token': auth_header.replace('Bearer ', '')}
    
    @app.route("/api/complaints", methods=["GET"])
    def get_complaints():
        """
        Fetch complaints based on user role
        - admin: all complaints
        - officer: complaints for their department
        - citizen: only their own complaints
        """
        try:
            # Get user email from query parameter (frontend sends this)
            user_email = request.args.get('user_email')
            user_role = request.args.get('user_role')
            user_dept = request.args.get('user_dept')
            
            if not user_email or not user_role:
                return jsonify({"error": "Missing user info"}), 400
            
            # Build Supabase query
            query = supabase.from_('complaints').select('*')
            
            # Apply role-based filtering
            if user_role == 'admin':
                # Admin sees all complaints
                pass
            elif user_role == 'officer':
                # Officer sees only their department's complaints
                if user_dept:
                    query = query.eq('department', user_dept)
            elif user_role == 'citizen':
                # Citizen sees only their own complaints
                query = query.eq('user_email', user_email)
            else:
                return jsonify({"error": "Invalid role"}), 400
            
            response = query.execute()
            return jsonify(response.data), 200
            
        except Exception as e:
            logger.error(f"Error fetching complaints: {e}")
            return jsonify({"error": "Failed to fetch complaints"}), 500
    
    @app.route("/api/complaints/<complaint_id>", methods=["PATCH"])
    def update_complaint(complaint_id):
        """
        Update complaint status
        Only officers and admins can update
        """
        try:
            user_email = request.args.get('user_email')
            user_role = request.args.get('user_role')
            data = request.get_json()
            
            # Verify authorization
            if user_role not in ['admin', 'officer']:
                return jsonify({"error": "Unauthorized"}), 403
            
            # Validate status
            new_status = data.get('status')
            if new_status and new_status not in VALID_STATUSES:
                return jsonify({"error": f"Invalid status. Must be one of {VALID_STATUSES}"}), 400
            
            # Validate department reassignment
            new_dept = data.get('department')
            if new_dept and new_dept not in VALID_DEPARTMENTS:
                return jsonify({"error": f"Invalid department"}), 400
            
            # Update complaint
            update_data = {}
            if new_status:
                update_data['status'] = new_status
            if new_dept:
                update_data['department'] = new_dept
            if 'notes' in data:
                update_data['notes'] = data['notes']
            
            response = supabase.from_('complaints').update(update_data).eq('id', complaint_id).execute()
            
            if not response.data:
                return jsonify({"error": "Complaint not found"}), 404
            
            logger.info(f"Updated complaint {complaint_id}: {update_data}")
            return jsonify(response.data[0]), 200
            
        except Exception as e:
            logger.error(f"Error updating complaint: {e}")
            return jsonify({"error": "Failed to update complaint"}), 500
    
    @app.route("/api/analytics", methods=["GET"])
    def get_analytics():
        """
        Get analytics for admin dashboard including category distribution
        """
        try:
            response = supabase.from_('complaints').select('*').execute()
            complaints = response.data or []
            
            total = len(complaints)
            resolved = len([c for c in complaints if c['status'] == 'resolved'])
            pending = len([c for c in complaints if c['status'] in ['submitted', 'assigned', 'in_progress']])
            
            # Calculate category distribution
            categories = {}
            for complaint in complaints:
                category = complaint.get('category', 'unknown')
                categories[category] = categories.get(category, 0) + 1
            
            return jsonify({
                "total": total,
                "resolved": resolved,
                "pending": pending,
                "categories": categories
            }), 200
            
        except Exception as e:
            logger.error(f"Error fetching analytics: {e}")
            return jsonify({"error": "Failed to fetch analytics"}), 500
    
    @app.route("/api/user-complaints", methods=["GET"])
    def get_user_complaints():
        """
        Get complaints for logged-in citizen user
        """
        try:
            user_email = request.args.get('user_email')
            
            if not user_email:
                return jsonify({"error": "Missing user email"}), 400
            
            response = supabase.from_('complaints').select('*').eq('user_email', user_email).execute()
            
            return jsonify(response.data or []), 200
            
        except Exception as e:
            logger.error(f"Error fetching user complaints: {e}")
            return jsonify({"error": "Failed to fetch complaints"}), 500
    
    @app.route("/api/admin/users", methods=["GET"])
    def get_all_users():
        """
        Get all users (admin only)
        """
        try:
            admin_email = request.args.get('admin_email')
            admin_role = request.args.get('admin_role')
            
            # Verify admin access
            if admin_role != 'admin':
                return jsonify({"error": "Unauthorized - Admin access required"}), 403
            
            response = supabase.from_('users').select('*').execute()
            return jsonify(response.data or []), 200
            
        except Exception as e:
            logger.error(f"Error fetching users: {e}")
            return jsonify({"error": "Failed to fetch users"}), 500
    
    @app.route("/api/admin/users/assign-role", methods=["POST"])
    def assign_user_role():
        """
        Assign or update user role by email
        Expected body: {"email": "user@example.com", "role": "officer|worker|citizen", "department": "Road Department"}
        """
        try:
            admin_email = request.args.get('admin_email')
            admin_role = request.args.get('admin_role')
            
            # Verify admin access
            if admin_role != 'admin':
                return jsonify({"error": "Unauthorized - Admin access required"}), 403
            
            data = request.get_json()
            target_email = data.get('email')
            new_role = data.get('role', 'citizen')
            department = data.get('department')
            
            if not target_email:
                return jsonify({"error": "Missing email"}), 400
            
            # Validate role
            valid_roles = ['citizen', 'officer', 'worker']
            if new_role not in valid_roles:
                return jsonify({"error": f"Invalid role. Must be one of {valid_roles}"}), 400
            
            # Check if user exists
            check_response = supabase.from_('users').select('*').eq('email', target_email).execute()
            
            if check_response.data:
                # Update existing user
                update_data = {'role': new_role}
                if department:
                    update_data['department'] = department
                
                response = supabase.from_('users').update(update_data).eq('email', target_email).execute()
                
                if response.data:
                    logger.info(f"Updated user {target_email}: role={new_role}, dept={department}")
                    return jsonify({
                        "success": True,
                        "message": f"User {target_email} role updated to {new_role}",
                        "user": response.data[0]
                    }), 200
                else:
                    return jsonify({"error": "Failed to update user"}), 500
            else:
                # Create new user
                new_user = {
                    'email': target_email,
                    'role': new_role,
                    'department': department or None
                }
                
                response = supabase.from_('users').insert([new_user]).execute()
                
                if response.data:
                    logger.info(f"Created new user: {target_email}, role={new_role}")
                    return jsonify({
                        "success": True,
                        "message": f"New user {target_email} created with role {new_role}",
                        "user": response.data[0]
                    }), 201
                else:
                    return jsonify({"error": "Failed to create user"}), 500
        
        except Exception as e:
            logger.error(f"Error assigning user role: {e}")
            return jsonify({"error": "Failed to assign role"}), 500
