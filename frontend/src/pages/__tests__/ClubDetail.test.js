import React from 'react';
import { screen } from '@testing-library/react';
import ClubDetail from '../ClubDetail';
import clubService from '../../services/club.service';
import { renderWithProviders, fixtures } from '../../testUtils';

jest.mock('../../services/club.service');

/**
 * Regression suite for a page that used to render "Club not found" every single
 * time: it read `clubId` from a /clubs/:clubName route, called service methods
 * that did not exist, read `data.members` instead of `memberships`, and
 * displayed club_name/category/faculty_advisor, none of which the model has.
 */
describe('ClubDetail', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    clubService.getClubByName.mockResolvedValue({ data: fixtures.club });
    clubService.getUserClubs.mockResolvedValue({ data: fixtures.myClubs });
  });

  const renderPage = (options = {}) =>
    renderWithProviders(<ClubDetail />, {
      route: '/clubs/Coding%20Club',
      path: '/clubs/:clubName',
      ...options,
    });

  it('loads the club named in the route', async () => {
    renderPage();

    expect(await screen.findByRole('heading', { name: 'Coding Club' })).toBeInTheDocument();
    expect(clubService.getClubByName).toHaveBeenCalledWith('Coding Club');
    expect(screen.queryByText('Club not found')).not.toBeInTheDocument();
  });

  it('shows the real club fields rather than phantom ones', async () => {
    renderPage();

    expect(await screen.findByText('Hackathons and open source.')).toBeInTheDocument();
    expect(screen.getByText('Technical')).toBeInTheDocument();
    expect(screen.queryByText(/Faculty Advisor/i)).not.toBeInTheDocument();
  });

  it('lists members read from `memberships`', async () => {
    renderPage();

    expect(await screen.findByText('Members (2)')).toBeInTheDocument();
    expect(screen.getByText('Student One')).toBeInTheDocument();
    expect(screen.getByText('Student Two')).toBeInTheDocument();
  });

  it('recognises the signed-in user as a member and offers Leave', async () => {
    renderPage();

    expect(await screen.findByText('You are a member of this club')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Leave Club/i })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /^Join Club$/i })).not.toBeInTheDocument();
  });

  it('offers Join when the user is not a member', async () => {
    clubService.getUserClubs.mockResolvedValue({ data: [] });
    renderPage();

    expect(await screen.findByRole('button', { name: /Join Club/i })).toBeInTheDocument();
    expect(screen.queryByText('You are a member of this club')).not.toBeInTheDocument();
  });

  it('shows admin actions only to admins', async () => {
    renderPage();
    await screen.findByRole('heading', { name: 'Coding Club' });
    expect(screen.queryByRole('button', { name: /Add Member/i })).not.toBeInTheDocument();
  });

  it('reports failure without crashing when the club cannot be loaded', async () => {
    clubService.getClubByName.mockRejectedValue(new Error('boom'));
    renderPage();

    expect(await screen.findByText('Club not found')).toBeInTheDocument();
  });
});
