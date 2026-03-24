import React from 'react';
import '../styles/Components.css';

interface ErrorMessageProps {
  message: string;
  title?: string;
  onRetry?: () => void;
  onDismiss?: () => void;
  type?: 'error' | 'warning' | 'info';
}

export const ErrorMessage: React.FC<ErrorMessageProps> = ({
  message,
  title,
  onRetry,
  onDismiss,
  type = 'error',
}) => {
  return (
    <div className={`error-message error-message-${type}`}>
      <div className="error-content">
        {title && <h4 className="error-title">{title}</h4>}
        <p className="error-text">{message}</p>
      </div>
      {(onRetry || onDismiss) && (
        <div className="error-actions">
          {onRetry && (
            <button className="error-btn error-btn-retry" onClick={onRetry}>
              Retry
            </button>
          )}
          {onDismiss && (
            <button className="error-btn error-btn-dismiss" onClick={onDismiss}>
              Dismiss
            </button>
          )}
        </div>
      )}
    </div>
  );
};
