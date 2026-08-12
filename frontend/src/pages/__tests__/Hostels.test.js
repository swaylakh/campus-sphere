import React from 'react';
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Hostels from '../Hostels';
import hostelService from '../../services/hostel.service';
import { renderWithProviders, fixtures, notFound } from '../../testUtils';

jest.mock('../../services/hostel.service');

describe('Hostels', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    hostelService.getAllHostels.mockResolvedValue({ data: fixtures.hostels });
    hostelService.getMyHostel.mockResolvedValue({ data: fixtures.myHostel });
    hostelService.assignHostel.mockResolvedValue({ data: {} });
    hostelService.unassignHostel.mockResolvedValue({ data: {} });
  });

  it('lists the hostels', async () => {
    renderWithProviders(<Hostels />);

    expect(await screen.findByText('Krishna Bhawan')).toBeInTheDocument();
    expect(screen.getByText('Gandhi Bhawan')).toBeInTheDocument();
  });

  it('marks the assigned hostel and offers Leave', async () => {
    // Regression: getMyHostel() was commented out, so assignedHostel stayed
    // null and both of these branches were unreachable dead UI.
    renderWithProviders(<Hostels />);

    expect(await screen.findByText('Your Hostel')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Leave Hostel/i })).toBeInTheDocument();
  });

  it('offers to move to a different hostel now that reassignment works', async () => {
    renderWithProviders(<Hostels />);
    expect(await screen.findByRole('button', { name: /Move Here/i })).toBeInTheDocument();
  });

  it('offers Assign Me when the user has no room', async () => {
    hostelService.getMyHostel.mockRejectedValue(notFound());
    renderWithProviders(<Hostels />);

    const buttons = await screen.findAllByRole('button', { name: /Assign Me/i });
    expect(buttons).toHaveLength(2);
    expect(screen.queryByText('Your Hostel')).not.toBeInTheDocument();
  });

  it('assigns using the hostel id, not the nonexistent hostel_id', async () => {
    hostelService.getMyHostel.mockRejectedValue(notFound());
    renderWithProviders(<Hostels />);

    const buttons = await screen.findAllByRole('button', { name: /Assign Me/i });
    await userEvent.click(buttons[0]);

    await waitFor(() => expect(hostelService.assignHostel).toHaveBeenCalledWith(3));
  });

  it('links to the detail page with a real id', async () => {
    renderWithProviders(<Hostels />);

    const links = await screen.findAllByRole('link', { name: /View Details/i });
    expect(links[0]).toHaveAttribute('href', '/hostels/3');
  });

  it('shows the derived room count', async () => {
    renderWithProviders(<Hostels />);
    await screen.findByText('Krishna Bhawan');
    expect(screen.getByText('10')).toBeInTheDocument();
  });
});
