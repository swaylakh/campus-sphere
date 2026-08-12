import React from 'react';
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ClubDetail from '../ClubDetail';
import clubService from '../../services/club.service';
import { renderWithProviders, fixtures, ADMIN, DEVELOPER } from '../../testUtils';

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
    clubService.getClubRequests.mockResolvedValue({ data: [] });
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

    // The fixture membership is a leader, so the chip names the role.
    expect(await screen.findByText('You are a leader of this club')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Leave Club/i })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Apply to Join/i })).not.toBeInTheDocument();
  });

  it('offers Apply when the user is not a member', async () => {
    clubService.getUserClubs.mockResolvedValue({ data: [] });
    renderPage();

    expect(await screen.findByRole('button', { name: /Apply to Join/i })).toBeInTheDocument();
    expect(screen.queryByText(/You are a .* of this club/)).not.toBeInTheDocument();
  });

  it('shows a pending application rather than membership', async () => {
    clubService.getUserClubs.mockResolvedValue({ data: fixtures.myClubsPending });
    renderPage();

    expect(await screen.findByText('Your application is pending')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Withdraw Application/i })).toBeInTheDocument();
  });

  it('shows the join-request queue to a club leader', async () => {
    clubService.getClubRequests.mockResolvedValue({
      data: [{
        id: 9,
        status: 'pending',
        user: { id_no: '2023A7PS0009G', name: 'Applicant Nine' },
        club: { name: 'Coding Club' },
      }],
    });
    renderPage();

    expect(await screen.findByText('Join requests (1)')).toBeInTheDocument();
    expect(screen.getByText('Applicant Nine')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Approve/i })).toBeInTheDocument();
  });

  it('approves a request through the service', async () => {
    clubService.getClubRequests.mockResolvedValue({
      data: [{
        id: 9,
        status: 'pending',
        user: { id_no: '2023A7PS0009G', name: 'Applicant Nine' },
        club: { name: 'Coding Club' },
      }],
    });
    clubService.approveMembership.mockResolvedValue({ data: {} });
    renderPage();

    await userEvent.click(await screen.findByRole('button', { name: /Approve/i }));
    await waitFor(() => expect(clubService.approveMembership).toHaveBeenCalledWith(9));
  });

  it('hides the request queue from an ordinary member', async () => {
    clubService.getUserClubs.mockResolvedValue({
      data: [{ ...fixtures.myClubs[0], role: 'member' }],
    });
    renderPage();

    await screen.findByRole('heading', { name: 'Coding Club' });
    expect(screen.queryByText(/Join requests/)).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Transfer Leadership/i })).not.toBeInTheDocument();
  });

  it('offers Transfer Leadership to the leader', async () => {
    renderPage();
    expect(
      await screen.findByRole('button', { name: /Transfer Leadership/i })
    ).toBeInTheDocument();
  });

  it('lets a leader manage the club but not delete it', async () => {
    renderPage();
    await screen.findByRole('heading', { name: 'Coding Club' });

    expect(screen.getByRole('button', { name: /Add Member/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^Edit$/i })).toBeInTheDocument();
    // Deleting a club stays with campus admins.
    expect(screen.queryByRole('button', { name: /^Delete$/i })).not.toBeInTheDocument();
  });

  it('hides management actions from a non-member', async () => {
    clubService.getUserClubs.mockResolvedValue({ data: [] });
    renderPage();
    await screen.findByRole('heading', { name: 'Coding Club' });

    expect(screen.queryByRole('button', { name: /Add Member/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /^Edit$/i })).not.toBeInTheDocument();
  });

  it('gives a developer the delete action', async () => {
    renderPage({ user: DEVELOPER });
    await screen.findByRole('heading', { name: 'Coding Club' });
    expect(screen.getByRole('button', { name: /^Delete$/i })).toBeInTheDocument();
  });

  it('withholds delete from a maintainer', async () => {
    // Removing a club from the catalogue is a developer action.
    renderPage({ user: ADMIN });
    await screen.findByRole('heading', { name: 'Coding Club' });
    expect(screen.queryByRole('button', { name: /^Delete$/i })).not.toBeInTheDocument();
    // ...but they can still manage the membership.
    expect(screen.getByRole('button', { name: /Add Member/i })).toBeInTheDocument();
  });

  it('reports failure without crashing when the club cannot be loaded', async () => {
    clubService.getClubByName.mockRejectedValue(new Error('boom'));
    renderPage();

    expect(await screen.findByText('Club not found')).toBeInTheDocument();
  });
});
