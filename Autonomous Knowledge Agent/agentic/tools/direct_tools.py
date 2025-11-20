"""Direct callable tool functions (not wrapped with MCP decorators)."""

import os
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Import models
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from data.models import cultpass, udahub

# Database setup
CULTPASS_DB_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'external', 'cultpass.db')
UDAHUB_DB_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'core', 'udahub.db')

cultpass_engine = create_engine(f"sqlite:///{CULTPASS_DB_PATH}", echo=False)
udahub_engine = create_engine(f"sqlite:///{UDAHUB_DB_PATH}", echo=False)

CultPassSession = sessionmaker(bind=cultpass_engine)
UdaHubSession = sessionmaker(bind=udahub_engine)


# CultPass Tools
def lookup_user(user_id: str) -> dict:
    """Get user information."""
    try:
        session = CultPassSession()
        user = session.query(cultpass.User).filter_by(user_id=user_id).first()
        session.close()
        
        if not user:
            return {"error": "User not found", "error_code": "NOT_FOUND"}
        
        return {
            "user_id": user.user_id,
            "full_name": user.full_name,
            "email": user.email,
            "is_blocked": user.is_blocked,
            "created_at": user.created_at.isoformat() if user.created_at else None
        }
    except Exception as e:
        return {"error": f"Database error: {str(e)}", "error_code": "DATABASE_ERROR"}


def get_subscription(user_id: str) -> dict:
    """Get subscription details."""
    try:
        session = CultPassSession()
        user = session.query(cultpass.User).filter_by(user_id=user_id).first()
        
        if not user:
            session.close()
            return {"error": "User not found", "error_code": "NOT_FOUND"}
        
        subscription = user.subscription
        if not subscription:
            session.close()
            return {"error": "No subscription found", "error_code": "NOT_FOUND"}
        
        result = {
            "user_id": user_id,
            "tier": subscription.tier,
            "status": subscription.status,
            "monthly_quota": subscription.monthly_quota,
            "started_at": subscription.started_at.isoformat() if subscription.started_at else None,
            "ended_at": subscription.ended_at.isoformat() if subscription.ended_at else None
        }
        
        session.close()
        return result
    except Exception as e:
        return {"error": f"Database error: {str(e)}", "error_code": "DATABASE_ERROR"}


def cancel_subscription(user_id: str, reason: str) -> dict:
    """Cancel subscription."""
    try:
        session = CultPassSession()
        user = session.query(cultpass.User).filter_by(user_id=user_id).first()
        
        if not user:
            session.close()
            return {"error": "User not found", "error_code": "NOT_FOUND"}
        
        subscription = user.subscription
        if not subscription:
            session.close()
            return {"error": "No subscription found", "error_code": "NOT_FOUND"}
        
        if subscription.status == 'cancelled':
            session.close()
            return {"error": "Subscription already cancelled", "error_code": "ALREADY_CANCELLED"}
        
        # Cancel subscription
        subscription.status = 'cancelled'
        subscription.ended_at = datetime.utcnow()
        
        session.commit()
        
        result = {
            "success": True,
            "user_id": user_id,
            "message": f"Subscription cancelled. Reason: {reason}",
            "ended_at": subscription.ended_at.isoformat()
        }
        
        session.close()
        return result
    except Exception as e:
        return {"error": f"Database error: {str(e)}", "error_code": "DATABASE_ERROR"}


def update_subscription_tier(user_id: str, new_tier: str) -> dict:
    """Update subscription tier."""
    try:
        session = CultPassSession()
        user = session.query(cultpass.User).filter_by(user_id=user_id).first()
        
        if not user:
            session.close()
            return {"error": "User not found", "error_code": "NOT_FOUND"}
        
        subscription = user.subscription
        if not subscription:
            session.close()
            return {"error": "No subscription found", "error_code": "NOT_FOUND"}
        
        if new_tier not in ['basic', 'premium']:
            session.close()
            return {"error": "Invalid tier. Must be 'basic' or 'premium'", "error_code": "VALIDATION_ERROR"}
        
        old_tier = subscription.tier
        subscription.tier = new_tier
        subscription.monthly_quota = 10 if new_tier == 'premium' else 3
        
        session.commit()
        
        result = {
            "success": True,
            "user_id": user_id,
            "old_tier": old_tier,
            "new_tier": new_tier,
            "monthly_quota": subscription.monthly_quota
        }
        
        session.close()
        return result
    except Exception as e:
        return {"error": f"Database error: {str(e)}", "error_code": "DATABASE_ERROR"}


def get_reservations(user_id: str) -> dict:
    """Get user reservations."""
    try:
        session = CultPassSession()
        user = session.query(cultpass.User).filter_by(user_id=user_id).first()
        
        if not user:
            session.close()
            return {"error": "User not found", "error_code": "NOT_FOUND"}
        
        reservations = []
        for res in user.reservations:
            reservations.append({
                "reservation_id": res.reservation_id,
                "experience_id": res.experience_id,
                "experience_title": res.experience.title if res.experience else "Unknown",
                "status": res.status,
                "when": res.when.isoformat() if res.when else None
            })
        
        session.close()
        return {"reservations": reservations, "count": len(reservations)}
    except Exception as e:
        return {"error": f"Database error: {str(e)}", "error_code": "DATABASE_ERROR"}


def cancel_reservation(reservation_id: str) -> dict:
    """Cancel reservation."""
    try:
        session = CultPassSession()
        reservation = session.query(cultpass.Reservation).filter_by(reservation_id=reservation_id).first()
        
        if not reservation:
            session.close()
            return {"error": "Reservation not found", "error_code": "NOT_FOUND"}
        
        if reservation.status == 'cancelled':
            session.close()
            return {"error": "Reservation already cancelled", "error_code": "ALREADY_CANCELLED"}
        
        reservation.status = 'cancelled'
        session.commit()
        
        result = {
            "success": True,
            "reservation_id": reservation_id,
            "message": "Reservation cancelled successfully"
        }
        
        session.close()
        return result
    except Exception as e:
        return {"error": f"Database error: {str(e)}", "error_code": "DATABASE_ERROR"}


def check_available_experiences() -> dict:
    """Check available experiences."""
    try:
        session = CultPassSession()
        experiences = session.query(cultpass.Experience).filter(
            cultpass.Experience.slots_available > 0
        ).all()
        
        result_list = []
        for exp in experiences:
            result_list.append({
                "experience_id": exp.experience_id,
                "title": exp.title,
                "location": exp.location,
                "when": exp.when.isoformat() if exp.when else None,
                "slots_available": exp.slots_available,
                "is_premium": exp.is_premium
            })
        
        session.close()
        return {"experiences": result_list, "count": len(result_list)}
    except Exception as e:
        return {"error": f"Database error: {str(e)}", "error_code": "DATABASE_ERROR"}


# UDA-Hub Tools
def update_ticket_status(ticket_id: str, status: str, main_issue_type: str = None) -> dict:
    """Update ticket status."""
    try:
        session = UdaHubSession()
        ticket = session.query(udahub.Ticket).filter_by(ticket_id=ticket_id).first()
        
        if not ticket:
            session.close()
            return {"error": "Ticket not found", "error_code": "NOT_FOUND"}
        
        metadata = ticket.ticket_metadata
        if not metadata:
            metadata = udahub.TicketMetadata(ticket_id=ticket_id)
            session.add(metadata)
        
        metadata.status = status
        if main_issue_type:
            metadata.main_issue_type = main_issue_type
        metadata.updated_at = datetime.utcnow()
        
        session.commit()
        session.close()
        
        return {
            "success": True,
            "ticket_id": ticket_id,
            "status": status,
            "main_issue_type": main_issue_type
        }
    except Exception as e:
        return {"error": f"Database error: {str(e)}", "error_code": "DATABASE_ERROR"}


def add_ticket_message(ticket_id: str, role: str, content: str) -> dict:
    """Add message to ticket."""
    try:
        session = UdaHubSession()
        ticket = session.query(udahub.Ticket).filter_by(ticket_id=ticket_id).first()
        
        if not ticket:
            session.close()
            return {"error": "Ticket not found", "error_code": "NOT_FOUND"}
        
        message = udahub.Message(
            ticket_id=ticket_id,
            role=role,
            content=content
        )
        session.add(message)
        session.commit()
        session.close()
        
        return {"success": True, "message": "Message added successfully"}
    except Exception as e:
        return {"error": f"Database error: {str(e)}", "error_code": "DATABASE_ERROR"}

