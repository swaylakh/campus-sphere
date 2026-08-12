import React from 'react';
import { Box, Button, Paper, Typography } from '@mui/material';

/**
 * Catches render-time errors anywhere below it so a single bad payload shows a
 * readable message instead of blanking the whole app.
 */
class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  componentDidCatch(error, errorInfo) {
    console.error('Unhandled UI error:', error, errorInfo);
  }

  handleReset = () => {
    this.setState({ error: null });
  };

  render() {
    if (!this.state.error) {
      return this.props.children;
    }

    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', mt: 6 }}>
        <Paper sx={{ p: 4, maxWidth: 560, textAlign: 'center' }}>
          <Typography variant="h5" gutterBottom>
            Something went wrong
          </Typography>
          <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
            This page failed to render. The details are in the browser console.
          </Typography>
          <Button variant="contained" onClick={this.handleReset}>
            Try again
          </Button>
        </Paper>
      </Box>
    );
  }
}

export default ErrorBoundary;
