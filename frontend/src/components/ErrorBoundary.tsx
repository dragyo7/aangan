import { Component, type ErrorInfo, type ReactNode } from 'react';
import { Button, Card } from './ui';

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  componentDidCatch(error: Error, _info: ErrorInfo): void {
    // Keep error logging minimal — never log private family payloads.
    if (import.meta.env.DEV) {
      console.error('Aangan UI error:', error.message);
    }
  }

  render() {
    if (this.state.hasError) {
      return (
        <main className="aangan-surface flex min-h-screen items-center justify-center p-6">
          <Card className="max-w-md p-8 text-center">
            <h1 className="font-display text-3xl font-semibold text-ink">
              Something went wrong
            </h1>
            <p className="mt-2 text-sm text-ink-muted">
              Aangan hit an unexpected hiccup on this screen. Your saved family memories are safe.
            </p>
            <div className="mt-5 flex justify-center gap-3">
              <Button onClick={() => window.location.reload()}>Reload page</Button>
              <Button
                variant="outline"
                onClick={() => {
                  this.setState({ hasError: false });
                  window.location.href = '/';
                }}
              >
                Go home
              </Button>
            </div>
          </Card>
        </main>
      );
    }
    return this.props.children;
  }
}
