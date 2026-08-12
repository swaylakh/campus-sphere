import React from 'react';
import { screen } from '@testing-library/react';
import Clubs from '../Clubs';
import clubService from '../../services/club.service';
import { renderWithProviders, fixtures } from '../../testUtils';

jest.mock('../../services/club.service');

describe('Clubs', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    clubService.getAllClubs.mockResolvedValue({ data: fixtures.clubs });
    clubService.getUserClubs.mockResolvedValue({ data: fixtures.myClubs });
  });

  it('lists every club', async () => {
    renderWithProviders(<Clubs />);

    expect(await screen.findByText('Coding Club')).toBeInTheDocument();
    expect(screen.getByText('Music Society')).toBeInTheDocument();
  });

  it('marks joined clubs as Member and offers Leave', async () => {
    // Regression: my_clubs returns membership objects, but the page mapped
    // `.name` over them, so joinedClubs was always empty -- the Member chip
    // never appeared and Leave was unreachable.
    renderWithProviders(<Clubs />);

    expect(await screen.findByText('Member')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Leave/i })).toBeInTheDocument();
  });

  it('offers Apply for clubs the user has not joined', async () => {
    renderWithProviders(<Clubs />);

    await screen.findByText('Coding Club');
    // Coding Club is joined, Music Society is not.
    expect(screen.getAllByText('Member')).toHaveLength(1);
    expect(screen.getByRole('button', { name: /^Apply$/i })).toBeInTheDocument();
  });

  it('shows a pending application as pending, not as membership', async () => {
    // Regression: the list page ignored `status`, so an application awaiting a
    // decision rendered as "Member" with a Leave button while the detail page
    // correctly said pending.
    clubService.getUserClubs.mockResolvedValue({ data: fixtures.myClubsPending });
    renderWithProviders(<Clubs />);

    expect(await screen.findByText('Application pending')).toBeInTheDocument();
    expect(screen.queryByText('Member')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Withdraw/i })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /^Leave$/i })).not.toBeInTheDocument();
  });

  it('links to the detail page using the club name', async () => {
    renderWithProviders(<Clubs />);

    const links = await screen.findAllByRole('link', { name: /View Details/i });
    expect(links[0]).toHaveAttribute('href', '/clubs/Coding%20Club');
  });

  it('hides Add Club from regular users', async () => {
    renderWithProviders(<Clubs />);
    await screen.findByText('Coding Club');
    expect(screen.queryByRole('button', { name: /Add Club/i })).not.toBeInTheDocument();
  });
});
