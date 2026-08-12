import React from 'react';
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Events from '../Events';
import eventService from '../../services/event.service';
import clubService from '../../services/club.service';
import { renderWithProviders, fixtures } from '../../testUtils';

jest.mock('../../services/event.service');
jest.mock('../../services/club.service');

describe('Events', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    eventService.getAllEvents.mockResolvedValue({ data: fixtures.events });
    clubService.getAllClubs.mockResolvedValue({ data: fixtures.clubs });
  });

  it('lists events with their organising club', async () => {
    renderWithProviders(<Events />);

    expect(await screen.findByText('Hackathon')).toBeInTheDocument();
    expect(screen.getByText('Coding Club')).toBeInTheDocument();
  });

  it('links each event to its detail page', async () => {
    // Regression: the /events/:eventId route existed but nothing in the UI
    // linked to it, so EventDetail was unreachable.
    renderWithProviders(<Events />);

    const link = await screen.findByRole('link', { name: /View Details/i });
    expect(link).toHaveAttribute('href', '/events/7');
  });

  it('requests future events only by default', async () => {
    renderWithProviders(<Events />);

    await screen.findByText('Hackathon');
    expect(eventService.getAllEvents).toHaveBeenCalledWith({ include_past: false });
  });

  it('re-requests with include_past when the toggle is switched on', async () => {
    renderWithProviders(<Events />);
    await screen.findByText('Hackathon');

    await userEvent.click(screen.getByRole('checkbox', { name: /Include past events/i }));

    await waitFor(() =>
      expect(eventService.getAllEvents).toHaveBeenCalledWith({ include_past: true })
    );
  });

  it('hides Add Event from regular users', async () => {
    renderWithProviders(<Events />);
    await screen.findByText('Hackathon');
    expect(screen.queryByRole('button', { name: /Add Event/i })).not.toBeInTheDocument();
  });
});
