import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { expect, it, vi } from 'vitest';
import { Button } from './Button';
it('handles an accessible click and defaults to non-submit', async () => { const action=vi.fn(); render(<Button onClick={action}>Refresh</Button>); const button=screen.getByRole('button',{name:'Refresh'}); expect(button).toHaveAttribute('type','button'); await userEvent.click(button); expect(action).toHaveBeenCalledOnce(); });
