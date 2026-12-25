import { Component, type ReactNode } from 'react';
export class ErrorBoundary extends Component<{children:ReactNode},{failed:boolean}> {
  state={failed:false};
  static getDerivedStateFromError(){return {failed:true};}
  render(){return this.state.failed?<main className="content"><h1>Unable to load the interface.</h1><p>Reload to retry. Your documents remain in the backend.</p><button className="button" onClick={()=>window.location.reload()}>Reload</button></main>:this.props.children;}
}
