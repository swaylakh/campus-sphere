import React from 'react';
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import EventDetail from '../EventDetail';
import eventService from '../../services/event.service';
import { renderWithProviders, fixtures, ADMIN } from '../../testUtils';

jest.mock('../../services/event.service');

/**
 * Regression suite for a page that always showed "Event not found": it called
 * getEventAttendees / getMyEvents / registerForEvent / unregisterFromEvent,
 * none of which existed on the service, and assumed event_name / event_date /
 * start_time / end_time / organizer instead of name / date_time / location.
 */
describe('EventDetail', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    eventService.getEventById.mockResolvedValue({ data: fixtures.event });
    eventService.getMyEvents.mockResolvedValue({ data: [] });
    eventService.registerForEvent.mockResolvedValue({ data: {} });
    eventService.unregisterFromEvent.mockResolvedValue({ data: {} });
  });

  const renderPage = (options = {}) =>
    renderWithProviders(<EventDetail />, {
      route: '/events/7',
      path: '/events/:eventId',
      ...options,
    });

  it('loads the event and shows the real fields', async () => {
    renderPage();

    expect(await screen.findByRole('heading', { name: 'Hackathon' })).toBeInTheDocument();
    expect(screen.getByText('Lab 302')).toBeInTheDocument();
    expect(screen.getByText('Build something in 24 hours.')).toBeInTheDocument();
    expect(screen.queryByText('Event not found')).not.toBeInTheDocument();
  });

  it('shows the organising club', async () => {
    renderPage();
    expect(await screen.findByText('Coding Club')).toBeInTheDocument();
  });

  it('lists participants from the nested user objects', async () => {
    renderPage();

    expect(await screen.findByText('Participants (1)')).toBeInTheDocument();
    expect(screen.getByText('Student Two')).toBeInTheDocument();
  });

  it('offers Register when the user is not signed up', async () => {
    renderPage();
    expect(await screen.findByRole('button', { name: /Register/i })).toBeInTheDocument();
  });

  it('registers via the service and refreshes', async () => {
    renderPage();
    const button = await screen.findByRole('button', { name: /Register/i });

    await userEvent.click(button);

    await waitFor(() => expect(eventService.registerForEvent).toHaveBeenCalledWith('7'));
    expect(eventService.getEventById).toHaveBeenCalledTimes(2);
  });

  it('offers Unregister when already registered', async () => {
    eventService.getMyEvents.mockResolvedValue({
      data: [{ id: 11, event: fixtures.event, attended: false }],
    });
    renderPage();

    expect(await screen.findByText('You are registered')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Unregister/i })).toBeInTheDocument();
  });

  it('closes registration on a past event instead of offering it', async () => {
    eventService.getEventById.mockResolvedValue({
      data: { ...fixtures.event, is_past: true },
    });
    renderPage();

    expect(await screen.findByText('Past event')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Registration closed/i })).toBeDisabled();
  });

  it('lets an admin toggle attendance', async () => {
    eventService.setAttendance.mockResolvedValue({ data: {} });
    renderPage({ user: ADMIN });

    const checkbox = await screen.findByRole('checkbox');
    await userEvent.click(checkbox);

    await waitFor(() => expect(eventService.setAttendance).toHaveBeenCalledWith(11, true));
  });

  it('hides admin controls from regular users', async () => {
    renderPage();
    await screen.findByRole('heading', { name: 'Hackathon' });
    expect(screen.queryByRole('button', { name: /^Edit$/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
  });

  it('reports failure without crashing when the event cannot be loaded', async () => {
    eventService.getEventById.mockRejectedValue(new Error('boom'));
    renderPage();

    expect(await screen.findByText('Event not found')).toBeInTheDocument();
  });
});
