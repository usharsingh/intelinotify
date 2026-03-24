"""
Monitoring Pipeline orchestrator that wires all components together.
Executes the complete monitoring flow from scraping to notification.
"""
from typing import Optional, List
from sqlalchemy.orm import Session
from datetime import timedelta
import logging

from .web_scraper import WebScraper, ScrapingResult
from .content_store import ContentStore
from .comparator import Comparator, ComparisonResult
from .feature_extractor import FeatureExtractor, FeatureConfig
from .ml_classifier import MLClassifier, TrainingExample
from .priority_assigner import PriorityAssigner, PriorityRules
from .alert_module import AlertModule
from ..models.website import MonitoredWebsite
from ..models.change import Change as ChangeModel
from ..models.feature import FeatureVector as FeatureVectorModel
from ..models.classification import Classification as ClassificationModel
from ..models.notification import Notification as NotificationModel
from ..config.config_manager import get_config_manager

logger = logging.getLogger(__name__)


class MonitoringPipeline:
    """
    Orchestrates the complete monitoring pipeline.
    
    Pipeline flow:
    1. Web_Scraper: Fetch content from URL
    2. Content_Store: Save snapshot
    3. Comparator: Detect changes
    4. Feature_Extractor: Extract features from changes
    5. ML_Classifier: Classify importance
    6. Priority_Assigner: Assign priority level
    7. Alert_Module: Generate and send notifications
    
    Features:
    - Error handling at each stage
    - Error isolation between monitoring tasks
    - Logging and metrics
    """
    
    def __init__(
        self,
        db: Session,
        scraper: Optional[WebScraper] = None,
        classifier: Optional[MLClassifier] = None,
        alert_module: Optional[AlertModule] = None
    ):
        """
        Initialize Monitoring Pipeline.
        
        Args:
            db: Database session
            scraper: Optional WebScraper instance
            classifier: Optional MLClassifier instance
            alert_module: Optional AlertModule instance
        """
        self.db = db
        
        # Load configuration
        config_manager = get_config_manager()
        
        # Initialize components
        self.scraper = scraper or WebScraper(
            timeout=config_manager.get_config("monitoring.request_timeout"),
            max_retries=config_manager.get_config("monitoring.max_retry_attempts"),
            backoff_factor=config_manager.get_config("monitoring.retry_backoff_factor")
        )
        
        self.content_store = ContentStore(db)
        
        self.comparator = Comparator(
            similarity_threshold=config_manager.get_config("feature_extraction.similarity_threshold")
        )
        
        feature_config = FeatureConfig(
            keywords=config_manager.get_config("feature_extraction.keywords"),
            similarity_method=config_manager.get_config("feature_extraction.similarity_method")
        )
        self.feature_extractor = FeatureExtractor(feature_config)
        
        self.classifier = classifier or MLClassifier(
            model_path=config_manager.get_config("ml.model_path")
        )
        
        priority_rules = PriorityRules(
            high_threshold=config_manager.get_config("ml.confidence_high_threshold"),
            medium_threshold=config_manager.get_config("ml.confidence_medium_threshold")
        )
        self.priority_assigner = PriorityAssigner(priority_rules)
        
        self.alert_module = alert_module or AlertModule()
        
        logger.info("Monitoring Pipeline initialized")
    
    def execute_monitoring(self, url: str) -> bool:
        """
        Execute complete monitoring pipeline for a URL.
        
        Args:
            url: Website URL to monitor
        
        Returns:
            True if successful, False if error occurred
        """
        try:
            logger.info(f"Starting monitoring pipeline for {url}")
            
            # Stage 1: Fetch content
            scraping_result = self._fetch_content(url)
            if scraping_result.error:
                logger.error(f"Scraping failed for {url}: {scraping_result.error}")
                return False
            
            # Stage 2: Save snapshot
            snapshot_id = self._save_snapshot(url, scraping_result.content)
            if not snapshot_id:
                logger.error(f"Failed to save snapshot for {url}")
                return False
            
            # Stage 3: Compare with previous snapshot
            comparison_result = self._compare_snapshots(url)
            if not comparison_result or not comparison_result.has_changes:
                logger.info(f"No changes detected for {url}")
                self._update_last_checked(url)
                return True
            
            logger.info(f"Detected {len(comparison_result.changes)} changes for {url}")
            
            # Stage 4-7: Process each change
            for change in comparison_result.changes:
                try:
                    self._process_change(change, comparison_result, url)
                except Exception as e:
                    logger.error(f"Error processing change: {e}", exc_info=True)
                    # Continue with other changes
                    continue
            
            # Update last checked time
            self._update_last_checked(url)
            
            logger.info(f"Monitoring pipeline completed successfully for {url}")
            return True
            
        except Exception as e:
            logger.error(f"Error in monitoring pipeline for {url}: {e}", exc_info=True)
            return False
    
    def _fetch_content(self, url: str) -> ScrapingResult:
        """Stage 1: Fetch content from URL."""
        logger.debug(f"Fetching content from {url}")
        return self.scraper.fetch_content(url)
    
    def _save_snapshot(self, url: str, content: str) -> Optional[int]:
        """Stage 2: Save snapshot to database."""
        try:
            logger.debug(f"Saving snapshot for {url}")
            snapshot_id = self.content_store.save_snapshot(url, content)
            return snapshot_id
        except Exception as e:
            logger.error(f"Error saving snapshot: {e}", exc_info=True)
            return None
    
    def _compare_snapshots(self, url: str) -> Optional[ComparisonResult]:
        """Stage 3: Compare current snapshot with previous."""
        try:
            logger.debug(f"Comparing snapshots for {url}")
            
            # Get latest two snapshots
            snapshots = self.content_store.get_snapshots_by_url(url, limit=2)
            
            if len(snapshots) < 2:
                logger.debug(f"Not enough snapshots to compare for {url}")
                return None
            
            current = snapshots[0]
            previous = snapshots[1]
            
            return self.comparator.compare_snapshots(current, previous)
            
        except Exception as e:
            logger.error(f"Error comparing snapshots: {e}", exc_info=True)
            return None
    
    def _process_change(
        self,
        change,
        comparison_result: ComparisonResult,
        url: str
    ) -> None:
        """Process a single change through the pipeline."""
        # Stage 4: Extract features
        features = self.feature_extractor.extract_features(
            change,
            total_changes=len(comparison_result.changes)
        )
        
        # Stage 5: Classify importance
        if not self.classifier.is_trained:
            logger.warning("ML classifier not trained, skipping classification")
            return
        
        classification = self.classifier.classify(features)
        
        # Stage 6: Assign priority
        priority = self.priority_assigner.assign_priority(classification)
        
        # Save to database
        change_id = self._save_change_to_db(change, comparison_result)
        if change_id:
            self._save_features_to_db(change_id, features)
            self._save_classification_to_db(change_id, classification, priority)
        
        # Stage 7: Generate and send notification (only for important changes)
        if classification.is_important and priority.level.value in ["HIGH", "MEDIUM"]:
            self._send_notification(change, priority, url, change_id)
    
    def _save_change_to_db(self, change, comparison_result: ComparisonResult) -> Optional[int]:
        """Save change to database."""
        try:
            change_model = ChangeModel(
                current_snapshot_id=comparison_result.current_snapshot_id,
                previous_snapshot_id=comparison_result.previous_snapshot_id,
                change_type=change.change_type.value,
                old_sentence=change.old_sentence,
                new_sentence=change.new_sentence,
                position=change.position
            )
            
            self.db.add(change_model)
            self.db.commit()
            self.db.refresh(change_model)
            
            return change_model.id
            
        except Exception as e:
            logger.error(f"Error saving change to database: {e}", exc_info=True)
            self.db.rollback()
            return None
    
    def _save_features_to_db(self, change_id: int, features) -> None:
        """Save feature vector to database."""
        try:
            feature_model = FeatureVectorModel(
                change_id=change_id,
                similarity_score=features.similarity_score,
                keyword_matches=features.keyword_matches,
                change_length=features.change_length,
                position_ratio=features.position_ratio,
                features=self.feature_extractor.features_to_dict(features)
            )
            
            self.db.add(feature_model)
            self.db.commit()
            
        except Exception as e:
            logger.error(f"Error saving features to database: {e}", exc_info=True)
            self.db.rollback()
    
    def _save_classification_to_db(
        self,
        change_id: int,
        classification,
        priority
    ) -> None:
        """Save classification to database."""
        try:
            # Get feature vector
            feature_vector = self.db.query(FeatureVectorModel).filter(
                FeatureVectorModel.change_id == change_id
            ).first()
            
            if not feature_vector:
                logger.error(f"Feature vector not found for change {change_id}")
                return
            
            classification_model = ClassificationModel(
                feature_vector_id=feature_vector.id,
                is_important=classification.is_important,
                confidence=classification.confidence,
                priority_level=priority.level.value
            )
            
            self.db.add(classification_model)
            self.db.commit()
            
        except Exception as e:
            logger.error(f"Error saving classification to database: {e}", exc_info=True)
            self.db.rollback()
    
    def _send_notification(
        self,
        change,
        priority,
        url: str,
        change_id: Optional[int]
    ) -> None:
        """Generate and send notification."""
        try:
            from .email_service import send_change_notification, send_slack_notification, send_webhook_notification

            # Generate notification
            notification = self.alert_module.generate_alert(
                change=change,
                priority=priority,
                url=url
            )

            delivery_status = "pending"

            # Save notification to database
            if change_id:
                notification_model = NotificationModel(
                    change_id=change_id,
                    priority_level=priority.level.value,
                    message=notification.change_description,
                    delivery_status=delivery_status
                )
                self.db.add(notification_model)
                self.db.commit()
                self.db.refresh(notification_model)
                notification.id = notification_model.id

            # Look up user_id for this URL
            website = self.db.query(MonitoredWebsite).filter(
                MonitoredWebsite.url == url
            ).first()
            user_id = website.user_id if website and website.user_id else None

            # Stamp user_id on the notification row
            if change_id and notification_model and user_id:
                notification_model.user_id = user_id
                self.db.commit()

            if user_id:
                sent = False
                sent |= send_change_notification(user_id, url, priority.level.value, notification.change_description)
                sent |= send_slack_notification(user_id, url, priority.level.value, notification.change_description)
                sent |= send_webhook_notification(user_id, url, priority.level.value, notification.change_description)
                delivery_status = "sent" if sent else "pending"

                if change_id and notification_model:
                    notification_model.delivery_status = delivery_status
                    self.db.commit()

            logger.info(f"Notification [{delivery_status}]: {priority.level.value} priority for {url}")

        except Exception as e:
            logger.error(f"Error sending notification: {e}", exc_info=True)
    
    def _update_last_checked(self, url: str) -> None:
        """Update last checked timestamp for website."""
        try:
            from datetime import datetime
            
            website = self.db.query(MonitoredWebsite).filter(
                MonitoredWebsite.url == url
            ).first()
            
            if website:
                website.last_checked_at = datetime.utcnow()
                self.db.commit()
                
        except Exception as e:
            logger.error(f"Error updating last checked time: {e}", exc_info=True)
            self.db.rollback()
    
    def train_classifier_if_needed(self) -> bool:
        """Train classifier if not already trained."""
        if self.classifier.is_trained:
            logger.info("Classifier already trained")
            return True
        
        try:
            logger.info("Training classifier with initial data...")
            
            # Create initial training data
            training_data = self.classifier.create_initial_training_data()
            
            # Train model
            metrics = self.classifier.train(training_data)
            
            logger.info(
                f"Classifier trained successfully: "
                f"Accuracy={metrics.accuracy:.3f}, F1={metrics.f1_score:.3f}"
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Error training classifier: {e}", exc_info=True)
            return False
