import React from 'react';
import { screen } from '@testing-library/react';
import Hostels from '../Hostels';
import hostelService from '../../services/hostel.service';
import { renderWithProviders, fixtures, notFound, STUDENT, ADMIN, DEVELOPER } from '../../testUtils';

jest.mock('../../services/hostel.service');

/**
 * Rooms are allocated by the campus administration. This page reports where a
 * student lives; it never lets anyone assign, move or remove themselves.
 */
describe('Hostels', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    hostelService.getAllHostels.mockResolvedValue({ data: fixtures.hostels });
    hostelService.getMyHostel.mockResolvedValue({ data: fixtures.myHostel });
  });

  it('lists the hostels', async () => {
    renderWithProviders(<Hostels />);

    expect(await screen.findByText('AH-1')).toBeInTheDocument();
    expect(screen.getByText('CH-3')).toBeInTheDocument();
    expect(screen.getByText('DH-1')).toBeInTheDocument();
  });

  it('marks the hostel the student lives in', async () => {
    // Regression: getMyHostel() was commented out, so assignedHostel stayed
    // null and the "Your Hostel" chip was unreachable dead UI.
    renderWithProviders(<Hostels />);

    expect(await screen.findByText('Your Hostel')).toBeInTheDocument();
  });

  it("labels boys' and girls' hostels", async () => {
    renderWithProviders(<Hostels />);
    // Fixtures are AH-1 (boys), CH-3 (girls), DH-1 (boys).
    await screen.findByText('AH-1');
    expect(screen.getAllByText("Boys' hostel")).toHaveLength(2);
    expect(screen.getAllByText("Girls' hostel")).toHaveLength(1);
  });

  it('offers a student no way to allocate themselves a room', async () => {
    renderWithProviders(<Hostels />);
    await screen.findByText('AH-1');

    expect(screen.queryByRole('button', { name: /Assign Me/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Move Here/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Leave Hostel/i })).not.toBeInTheDocument();
    expect(hostelService.assignHostel).not.toHaveBeenCalled();
  });

  it('offers an unallocated student nothing either', async () => {
    hostelService.getMyHostel.mockRejectedValue(notFound());
    renderWithProviders(<Hostels />);

    await screen.findByText('AH-1');
    expect(screen.queryByRole('button', { name: /Assign/i })).not.toBeInTheDocument();
    expect(screen.queryByText('Your Hostel')).not.toBeInTheDocument();
  });

  it('offers a staff account no room', async () => {
    hostelService.getMyHostel.mockRejectedValue(notFound());
    renderWithProviders(<Hostels />, { user: ADMIN });

    await screen.findByText('AH-1');
    expect(screen.queryByRole('button', { name: /Assign Me/i })).not.toBeInTheDocument();
  });

  it('hides Add Hostel from students and maintainers', async () => {
    // Creating hostels is catalogue work: developers only. A maintainer
    // allocates the rooms that exist.
    for (const user of [STUDENT, ADMIN]) {
      const { unmount } = renderWithProviders(<Hostels />, { user });
      await screen.findByText('AH-1');
      expect(screen.queryByRole('button', { name: /Add Hostel/i })).not.toBeInTheDocument();
      unmount();
    }
  });

  it('shows Add Hostel to a developer', async () => {
    renderWithProviders(<Hostels />, { user: DEVELOPER });
    await screen.findByText('AH-1');
    expect(screen.getByRole('button', { name: /Add Hostel/i })).toBeInTheDocument();
  });

  it('links to the detail page with a real id', async () => {
    // Regression: every hostel_id reference was undefined; the serializer
    // returns `id`.
    renderWithProviders(<Hostels />);

    const links = await screen.findAllByRole('link', { name: /View Details/i });
    expect(links[0]).toHaveAttribute('href', '/hostels/3');
  });

  it('shows the derived room count', async () => {
    renderWithProviders(<Hostels />);
    await screen.findByText('AH-1');
    expect(screen.getAllByText('40 rooms')).toHaveLength(fixtures.hostels.length);
  });
});
