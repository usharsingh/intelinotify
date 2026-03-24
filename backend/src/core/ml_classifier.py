"""
ML Classifier for classifying changes as important or non-important.
Uses Random Forest for binary classification with model persistence.
"""
import numpy as np
import joblib
from pathlib import Path
from typing import List, Optional, Tuple
from dataclasses import dataclass
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_score
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.utils.class_weight import compute_class_weight
import logging

from .feature_extractor import FeatureVector

logger = logging.getLogger(__name__)


@dataclass
class ClassificationResult:
    """Result of classifying a change."""
    is_important: bool
    confidence: float  # 0.0 to 1.0


@dataclass
class TrainingExample:
    """Training example with features and label."""
    features: FeatureVector
    label: bool  # True = important, False = non-important


@dataclass
class ModelMetrics:
    """Model performance metrics."""
    accuracy: float
    precision: float
    recall: float
    f1_score: float


class MLClassifier:
    """
    Classifies changes as important or non-important using Random Forest.
    
    Features:
    - Binary classification with Random Forest
    - Model persistence (save/load)
    - Cross-validation during training
    - Feature importance scores
    - Class imbalance handling
    """
    
    def __init__(
        self,
        model_path: Optional[str] = None,
        n_estimators: int = 100,
        max_depth: Optional[int] = None,
        random_state: int = 42
    ):
        """
        Initialize ML Classifier.
        
        Args:
            model_path: Path to save/load model
            n_estimators: Number of trees in the forest
            max_depth: Maximum depth of trees
            random_state: Random seed for reproducibility
        """
        self.model_path = Path(model_path) if model_path else Path("models/classifier.pkl")
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.random_state = random_state
        
        # Initialize model
        self.model = RandomForestClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            random_state=random_state,
            class_weight='balanced'  # Handle class imbalance
        )
        
        self.is_trained = False
        self.feature_names = [
            'similarity_score',
            'keyword_count',
            'change_length',
            'position_ratio',
            'is_added',
            'is_removed',
            'is_modified'
        ]
        
        # Try to load existing model
        if self.model_path.exists():
            self.load_model()
    
    def classify(self, features: FeatureVector) -> ClassificationResult:
        """
        Classify a change as important or non-important.
        
        Args:
            features: Feature vector to classify
        
        Returns:
            ClassificationResult with prediction and confidence
        
        Raises:
            RuntimeError: If model is not trained
        """
        if not self.is_trained:
            raise RuntimeError("Model is not trained. Train the model first or load a trained model.")
        
        # Convert features to array
        feature_array = self._features_to_array(features).reshape(1, -1)
        
        # Get prediction
        prediction = self.model.predict(feature_array)[0]
        
        # Get confidence (probability of positive class)
        probabilities = self.model.predict_proba(feature_array)[0]
        confidence = probabilities[1] if prediction else probabilities[0]
        
        return ClassificationResult(
            is_important=bool(prediction),
            confidence=float(confidence)
        )
    
    def train(
        self,
        training_data: List[TrainingExample],
        validation_split: float = 0.2
    ) -> ModelMetrics:
        """
        Train the classifier on training data.
        
        Args:
            training_data: List of training examples
            validation_split: Fraction of data to use for validation
        
        Returns:
            ModelMetrics with training performance
        
        Raises:
            ValueError: If insufficient training data
        """
        if len(training_data) < 10:
            raise ValueError(f"Insufficient training data: {len(training_data)} examples (minimum 10)")
        
        # Convert training data to arrays
        X = np.array([self._features_to_array(ex.features) for ex in training_data])
        y = np.array([ex.label for ex in training_data], dtype=int)
        
        logger.info(f"Training with {len(training_data)} examples")
        logger.info(f"Class distribution: {np.sum(y)} important, {len(y) - np.sum(y)} non-important")
        
        # Train model
        self.model.fit(X, y)
        self.is_trained = True
        
        # Evaluate with cross-validation
        cv_scores = cross_val_score(self.model, X, y, cv=min(5, len(training_data) // 2))
        logger.info(f"Cross-validation accuracy: {cv_scores.mean():.3f} (+/- {cv_scores.std():.3f})")
        
        # Get predictions for metrics
        y_pred = self.model.predict(X)
        
        # Calculate metrics
        metrics = ModelMetrics(
            accuracy=accuracy_score(y, y_pred),
            precision=precision_score(y, y_pred, zero_division=0),
            recall=recall_score(y, y_pred, zero_division=0),
            f1_score=f1_score(y, y_pred, zero_division=0)
        )
        
        logger.info(f"Training metrics: Accuracy={metrics.accuracy:.3f}, "
                   f"Precision={metrics.precision:.3f}, Recall={metrics.recall:.3f}, "
                   f"F1={metrics.f1_score:.3f}")
        
        # Save model
        self.save_model()
        
        return metrics
    
    def evaluate(self, validation_data: List[TrainingExample]) -> ModelMetrics:
        """
        Evaluate model on validation data.
        
        Args:
            validation_data: List of validation examples
        
        Returns:
            ModelMetrics with validation performance
        
        Raises:
            RuntimeError: If model is not trained
        """
        if not self.is_trained:
            raise RuntimeError("Model is not trained")
        
        if not validation_data:
            raise ValueError("Validation data is empty")
        
        # Convert validation data to arrays
        X = np.array([self._features_to_array(ex.features) for ex in validation_data])
        y = np.array([ex.label for ex in validation_data], dtype=int)
        
        # Get predictions
        y_pred = self.model.predict(X)
        
        # Calculate metrics
        metrics = ModelMetrics(
            accuracy=accuracy_score(y, y_pred),
            precision=precision_score(y, y_pred, zero_division=0),
            recall=recall_score(y, y_pred, zero_division=0),
            f1_score=f1_score(y, y_pred, zero_division=0)
        )
        
        logger.info(f"Validation metrics: Accuracy={metrics.accuracy:.3f}, "
                   f"Precision={metrics.precision:.3f}, Recall={metrics.recall:.3f}, "
                   f"F1={metrics.f1_score:.3f}")
        
        return metrics
    
    def get_feature_importance(self) -> List[Tuple[str, float]]:
        """
        Get feature importance scores.
        
        Returns:
            List of (feature_name, importance) tuples sorted by importance
        
        Raises:
            RuntimeError: If model is not trained
        """
        if not self.is_trained:
            raise RuntimeError("Model is not trained")
        
        importances = self.model.feature_importances_
        feature_importance = list(zip(self.feature_names, importances))
        feature_importance.sort(key=lambda x: x[1], reverse=True)
        
        return feature_importance
    
    def save_model(self, path: Optional[str] = None) -> None:
        """
        Save trained model to disk.
        
        Args:
            path: Optional path to save to (defaults to model_path)
        """
        if not self.is_trained:
            logger.warning("Attempting to save untrained model")
            return
        
        save_path = Path(path) if path else self.model_path
        save_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Save model and metadata
        model_data = {
            'model': self.model,
            'is_trained': self.is_trained,
            'feature_names': self.feature_names,
            'n_estimators': self.n_estimators,
            'max_depth': self.max_depth,
            'random_state': self.random_state
        }
        
        joblib.dump(model_data, save_path)
        logger.info(f"Model saved to {save_path}")
    
    def load_model(self, path: Optional[str] = None) -> bool:
        """
        Load trained model from disk.
        
        Args:
            path: Optional path to load from (defaults to model_path)
        
        Returns:
            True if load successful, False otherwise
        """
        load_path = Path(path) if path else self.model_path
        
        if not load_path.exists():
            logger.warning(f"Model file not found: {load_path}")
            return False
        
        try:
            model_data = joblib.load(load_path)
            
            self.model = model_data['model']
            self.is_trained = model_data['is_trained']
            self.feature_names = model_data['feature_names']
            self.n_estimators = model_data.get('n_estimators', self.n_estimators)
            self.max_depth = model_data.get('max_depth', self.max_depth)
            self.random_state = model_data.get('random_state', self.random_state)
            
            logger.info(f"Model loaded from {load_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False
    
    def _features_to_array(self, features: FeatureVector) -> np.ndarray:
        """
        Convert FeatureVector to numpy array.
        
        Args:
            features: FeatureVector object
        
        Returns:
            Numpy array of features
        """
        # Encode change type as one-hot
        change_type_encoding = {
            "ADDED": [1, 0, 0],
            "REMOVED": [0, 1, 0],
            "MODIFIED": [0, 0, 1]
        }
        
        change_type_vector = change_type_encoding.get(features.change_type, [0, 0, 0])
        
        # Combine all features
        feature_array = [
            features.similarity_score,
            len(features.keyword_matches),  # Number of keyword matches
            features.change_length,
            features.position_ratio,
        ] + change_type_vector
        
        return np.array(feature_array, dtype=np.float32)
    
    def create_initial_training_data(self) -> List[TrainingExample]:
        """
        Create initial synthetic training data for bootstrapping.
        
        Returns:
            List of synthetic training examples
        """
        from .feature_extractor import FeatureVector
        
        training_examples = []
        
        # Important changes (label=True)
        # High keyword matches, significant length
        for _ in range(30):
            features = FeatureVector(
                similarity_score=np.random.uniform(0.3, 0.7),
                keyword_matches=['important', 'critical', 'breaking'],
                change_length=np.random.randint(100, 500),
                position_ratio=np.random.uniform(0.0, 0.5),  # Top of page
                change_type='MODIFIED'
            )
            training_examples.append(TrainingExample(features=features, label=True))
        
        # Non-important changes (label=False)
        # Low keyword matches, small length
        for _ in range(30):
            features = FeatureVector(
                similarity_score=np.random.uniform(0.7, 1.0),
                keyword_matches=[],
                change_length=np.random.randint(10, 100),
                position_ratio=np.random.uniform(0.5, 1.0),  # Bottom of page
                change_type='MODIFIED'
            )
            training_examples.append(TrainingExample(features=features, label=False))
        
        # Added content with keywords (important)
        for _ in range(20):
            features = FeatureVector(
                similarity_score=0.0,
                keyword_matches=['new', 'release', 'update'],
                change_length=np.random.randint(150, 400),
                position_ratio=np.random.uniform(0.0, 0.4),
                change_type='ADDED'
            )
            training_examples.append(TrainingExample(features=features, label=True))
        
        # Small additions without keywords (not important)
        for _ in range(20):
            features = FeatureVector(
                similarity_score=0.0,
                keyword_matches=[],
                change_length=np.random.randint(5, 50),
                position_ratio=np.random.uniform(0.6, 1.0),
                change_type='ADDED'
            )
            training_examples.append(TrainingExample(features=features, label=False))
        
        logger.info(f"Created {len(training_examples)} synthetic training examples")
        return training_examples
