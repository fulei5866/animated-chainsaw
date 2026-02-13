"""
Stock price prediction models.
"""

from typing import List, Dict, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class StockPredictor:
    """Machine learning-based stock price prediction."""
    
    def __init__(self, model_type: str = "linear"):
        """
        Initialize stock predictor.
        
        Args:
            model_type: Type of prediction model ('linear', 'lstm', 'arima')
        """
        self.model_type = model_type
        self.model = None
        self.is_trained = False
    
    def train(self, prices: List[float], features: Optional[Dict] = None) -> None:
        """
        Train the prediction model.
        
        Args:
            prices: Historical price data
            features: Optional additional features for training
        """
        if len(prices) < 30:
            raise ValueError("Need at least 30 data points for training")
        
        logger.info(f"Training {self.model_type} model with {len(prices)} data points")
        
        # Placeholder for actual model training
        # In production, this would implement actual ML models
        self.is_trained = True
        logger.info("Model training completed")
    
    def predict(self, periods: int = 1) -> List[float]:
        """
        Predict future prices.
        
        Args:
            periods: Number of periods to predict
            
        Returns:
            List of predicted prices
        """
        if not self.is_trained:
            raise ValueError("Model must be trained before prediction")
        
        logger.info(f"Predicting {periods} future periods")
        
        # Placeholder prediction
        # In production, this would use trained model for actual prediction
        predictions = [0.0] * periods
        
        return predictions
    
    def evaluate(self, actual_prices: List[float], predicted_prices: List[float]) -> Dict[str, float]:
        """
        Evaluate model performance.
        
        Args:
            actual_prices: Actual price values
            predicted_prices: Predicted price values
            
        Returns:
            Dictionary of performance metrics
        """
        if len(actual_prices) != len(predicted_prices):
            raise ValueError("Actual and predicted prices must have same length")
        
        # Calculate metrics
        errors = [abs(actual - pred) for actual, pred in zip(actual_prices, predicted_prices)]
        mae = sum(errors) / len(errors)  # Mean Absolute Error
        
        squared_errors = [(actual - pred) ** 2 for actual, pred in zip(actual_prices, predicted_prices)]
        mse = sum(squared_errors) / len(squared_errors)  # Mean Squared Error
        rmse = mse ** 0.5  # Root Mean Squared Error
        
        # Calculate accuracy (within 5% tolerance)
        correct = sum(1 for e, a in zip(errors, actual_prices) if e / a <= 0.05)
        accuracy = (correct / len(actual_prices)) * 100
        
        metrics = {
            'mae': round(mae, 2),
            'mse': round(mse, 2),
            'rmse': round(rmse, 2),
            'accuracy': round(accuracy, 2)
        }
        
        logger.info(f"Model evaluation: {metrics}")
        return metrics
    
    def get_confidence_interval(self, prediction: float, confidence: float = 0.95) -> Tuple[float, float]:
        """
        Calculate confidence interval for prediction.
        
        Args:
            prediction: Predicted value
            confidence: Confidence level (default: 0.95 for 95%)
            
        Returns:
            Tuple of (lower_bound, upper_bound)
        """
        # Simplified confidence interval calculation
        # In production, this would be based on model's actual uncertainty
        margin = prediction * 0.1  # 10% margin as placeholder
        
        lower = prediction - margin
        upper = prediction + margin
        
        logger.debug(f"Confidence interval ({confidence*100}%): [{lower:.2f}, {upper:.2f}]")
        return (round(lower, 2), round(upper, 2))


def simple_moving_average_prediction(prices: List[float], window: int = 5) -> float:
    """
    Simple prediction based on moving average.
    
    Args:
        prices: Historical prices
        window: Window size for moving average
        
    Returns:
        Predicted next price
    """
    if len(prices) < window:
        raise ValueError(f"Need at least {window} prices")
    
    recent_prices = prices[-window:]
    prediction = sum(recent_prices) / window
    
    logger.debug(f"SMA prediction ({window} period): {prediction:.2f}")
    return round(prediction, 2)


def linear_trend_prediction(prices: List[float]) -> float:
    """
    Simple linear trend prediction.
    
    Args:
        prices: Historical prices
        
    Returns:
        Predicted next price
    """
    if len(prices) < 2:
        raise ValueError("Need at least 2 prices")
    
    n = len(prices)
    x = list(range(n))
    
    # Calculate slope using simple linear regression
    x_mean = sum(x) / n
    y_mean = sum(prices) / n
    
    numerator = sum((x[i] - x_mean) * (prices[i] - y_mean) for i in range(n))
    denominator = sum((x[i] - x_mean) ** 2 for i in range(n))
    
    if denominator == 0:
        return prices[-1]
    
    slope = numerator / denominator
    intercept = y_mean - slope * x_mean
    
    # Predict next value
    prediction = slope * n + intercept
    
    logger.debug(f"Linear trend prediction: {prediction:.2f}")
    return round(prediction, 2)
