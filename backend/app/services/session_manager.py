"""
Session Management Service

Handle user sessions, tracking, and cleanup.

Author: Medical RAG Team
Phase: 5 - Backend API
"""

from datetime import datetime, timedelta
from typing import Optional, List
from sqlalchemy.orm import Session as DBSession
import logging

from app.models.user import Session, User
from app.core.security import generate_session_id
from app.core.config import settings

logger = logging.getLogger(__name__)


class SessionManager:
    """
    Manage user sessions.
    
    Tracks active sessions, enforces session limits, and handles cleanup.
    """
    
    def __init__(self, db: DBSession):
        self.db = db
    
    def create_session(
        self,
        user_id: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        duration_hours: int = 24
    ) -> Session:
        """
        Create a new session for user.
        
        Args:
            user_id: User ID
            ip_address: Client IP address
            user_agent: Client user agent
            duration_hours: Session duration in hours
            
        Returns:
            New session object
        """
        session_id = generate_session_id()
        expires_at = datetime.utcnow() + timedelta(hours=duration_hours)
        
        session = Session(
            session_id=session_id,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            expires_at=expires_at,
            is_active=True
        )
        
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        
        logger.info(f"Session created for user {user_id}: {session_id}")
        
        return session
    
    def get_session(self, session_id: str) -> Optional[Session]:
        """
        Get session by ID.
        
        Args:
            session_id: Session ID
            
        Returns:
            Session object or None
        """
        session = self.db.query(Session).filter(
            Session.session_id == session_id,
            Session.is_active == True
        ).first()
        
        # Check if expired
        if session and datetime.utcnow() > session.expires_at:
            session.is_active = False
            self.db.commit()
            return None
        
        return session
    
    def update_session_activity(self, session_id: str):
        """
        Update last activity timestamp for session.
        """
        session = self.get_session(session_id)
        if session:
            session.last_activity = datetime.utcnow()
            self.db.commit()
    
    def revoke_session(self, session_id: str) -> bool:
        """
        Revoke (deactivate) a session.
        
        Args:
            session_id: Session ID to revoke
            
        Returns:
            True if session was revoked
        """
        session = self.db.query(Session).filter(
            Session.session_id == session_id
        ).first()
        
        if session:
            session.is_active = False
            self.db.commit()
            logger.info(f"Session revoked: {session_id}")
            return True
        
        return False
    
    def revoke_user_sessions(self, user_id: str) -> int:
        """
        Revoke all sessions for a user.
        
        Useful for logout all devices.
        
        Args:
            user_id: User ID
            
        Returns:
            Number of sessions revoked
        """
        count = self.db.query(Session).filter(
            Session.user_id == user_id,
            Session.is_active == True
        ).update({"is_active": False})
        
        self.db.commit()
        
        logger.info(f"Revoked {count} sessions for user {user_id}")
        
        return count
    
    def get_user_sessions(self, user_id: str, active_only: bool = True) -> List[Session]:
        """
        Get all sessions for a user.
        
        Args:
            user_id: User ID
            active_only: Only return active sessions
            
        Returns:
            List of sessions
        """
        query = self.db.query(Session).filter(Session.user_id == user_id)
        
        if active_only:
            query = query.filter(Session.is_active == True)
        
        return query.order_by(Session.created_at.desc()).all()
    
    def cleanup_expired_sessions(self) -> int:
        """
        Clean up expired sessions.
        
        Should be run periodically (e.g., daily cron job).
        
        Returns:
            Number of sessions cleaned up
        """
        now = datetime.utcnow()
        
        count = self.db.query(Session).filter(
            Session.expires_at < now
        ).update({"is_active": False})
        
        self.db.commit()
        
        logger.info(f"Cleaned up {count} expired sessions")
        
        return count
    
    def get_session_stats(self, user_id: Optional[str] = None) -> dict:
        """
        Get session statistics.
        
        Args:
            user_id: Optional user ID to filter by
            
        Returns:
            Dictionary with stats
        """
        query = self.db.query(Session)
        
        if user_id:
            query = query.filter(Session.user_id == user_id)
        
        total = query.count()
        active = query.filter(Session.is_active == True).count()
        expired = query.filter(
            Session.expires_at < datetime.utcnow()
        ).count()
        
        return {
            "total_sessions": total,
            "active_sessions": active,
            "expired_sessions": expired
        }
