import React from 'react';
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Hostels from '../Hostels';
import hostelService from '../../services/hostel.service';
import { renderWithProviders, fixtures, notFound, STUDENT, ADMIN } from '../../testUtils';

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

    expect(await screen.findByText('AH-1')).toBeInTheDocument();
    expect(screen.getByText('CH-3')).toBeInTheDocument();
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

    // AH-1 and DH-1 are boys' hostels; CH-3 is not offered.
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
    await screen.findByText('AH-1');
    expect(screen.getAllByText('40 rooms')).toHaveLength(fixtures.hostels.length);
  });

  it("labels boys' and girls' hostels", async () => {
    renderWithProviders(<Hostels />);
    // Fixtures are AH-1 (boys), CH-3 (girls), DH-1 (boys).
    await screen.findByText('AH-1');
    expect(screen.getAllByText("Boys' hostel")).toHaveLength(2);
    expect(screen.getAllByText("Girls' hostel")).toHaveLength(1);
  });

  it('does not offer a male student a place in a girls hostel', async () => {
    hostelService.getMyHostel.mockRejectedValue(notFound());
    renderWithProviders(<Hostels />);

    // Only the two boys' hostels are offered; CH-3 has no button at all.
    const buttons = await screen.findAllByRole('button', { name: /Assign Me/i });
    expect(buttons).toHaveLength(2);
  });

  it('offers a female student only the girls hostel', async () => {
    hostelService.getMyHostel.mockRejectedValue(notFound());
    renderWithProviders(<Hostels />, { user: { ...STUDENT, gender: 'female' } });

    const buttons = await screen.findAllByRole('button', { name: /Assign Me/i });
    expect(buttons).toHaveLength(1);
  });

  it('never offers a staff account a room', async () => {
    // Maintainers and developers administer hostels; they are not residents,
    // and the server rejects the assignment outright.
    hostelService.getMyHostel.mockRejectedValue(notFound());
    renderWithProviders(<Hostels />, { user: ADMIN });

    await screen.findByText('AH-1');
    expect(screen.queryByRole('button', { name: /Assign Me/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Move Here/i })).not.toBeInTheDocument();
    // They still get the administrative action.
    expect(screen.getByRole('button', { name: /Add Hostel/i })).toBeInTheDocument();
  });
});
