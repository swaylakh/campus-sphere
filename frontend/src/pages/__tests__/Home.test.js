import React from 'react';
import { screen } from '@testing-library/react';
import Home from '../Home';
import courseService from '../../services/course.service';
import clubService from '../../services/club.service';
import eventService from '../../services/event.service';
import hostelService from '../../services/hostel.service';
import { renderWithProviders, fixtures, notFound } from '../../testUtils';

jest.mock('../../services/course.service');
jest.mock('../../services/club.service');
jest.mock('../../services/event.service');
jest.mock('../../services/hostel.service');

describe('Home dashboard', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    courseService.getAllEnrollments.mockResolvedValue({ data: fixtures.enrollments });
    clubService.getUserClubs.mockResolvedValue({ data: fixtures.myClubs });
    eventService.getAllEvents.mockResolvedValue({ data: fixtures.events });
    hostelService.getMyHostel.mockResolvedValue({ data: fixtures.myHostel });
  });

  it('shows only the enrolled courses, not the whole catalogue', async () => {
    // Regression: this card called getAllCourses() and listed every course in
    // the database under the heading "My Courses".
    renderWithProviders(<Home />);

    expect(await screen.findByText('Data Structures')).toBeInTheDocument();
    expect(courseService.getAllEnrollments).toHaveBeenCalled();
    expect(courseService.getAllCourses).not.toHaveBeenCalled();
  });

  it('excludes courses that are only applied for', async () => {
    renderWithProviders(<Home />);

    expect(await screen.findByText('Data Structures')).toBeInTheDocument();
    // CS F372 is pending, so it is not one of "My Courses".
    expect(screen.queryByText('Operating Systems')).not.toBeInTheDocument();
  });

  it('excludes clubs that are only applied for', async () => {
    clubService.getUserClubs.mockResolvedValue({ data: fixtures.myClubsPending });
    renderWithProviders(<Home />);

    expect(await screen.findByText('You are not a member of any clubs.')).toBeInTheDocument();
  });

  it('states accurately when the user has no enrollments', async () => {
    courseService.getAllEnrollments.mockResolvedValue({ data: [] });
    renderWithProviders(<Home />);

    expect(await screen.findByText('You are not enrolled in any courses.')).toBeInTheDocument();
  });

  it('shows the user clubs with their role', async () => {
    renderWithProviders(<Home />);

    expect(await screen.findByText('Coding Club')).toBeInTheDocument();
    expect(screen.getByText(/Role: leader/)).toBeInTheDocument();
  });

  it('shows the upcoming events with a club name', async () => {
    renderWithProviders(<Home />);

    const eventName = await screen.findByText('Hackathon');
    // The event line reads "<date> | <club name>". Regression: it rendered
    // event.club_name against a serializer that only returned `club`, so the
    // club half of that line came out blank.
    const eventLine = eventName.parentElement;
    expect(eventLine).toHaveTextContent('Coding Club');
  });

  it('shows the hostel card with the assigned room', async () => {
    renderWithProviders(<Home />);

    expect(await screen.findByText('AH-1')).toBeInTheDocument();
    expect(screen.getByText(/Room 104/)).toBeInTheDocument();
  });

  it('treats an unassigned hostel (404) as a normal state', async () => {
    hostelService.getMyHostel.mockRejectedValue(notFound());
    renderWithProviders(<Home />);

    expect(
      await screen.findByText('You are not assigned to a hostel room.')
    ).toBeInTheDocument();
  });
});
