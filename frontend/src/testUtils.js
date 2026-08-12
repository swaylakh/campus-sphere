/* eslint-disable import/first */
import React from 'react';
import { render } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { ThemeProvider } from '@mui/material';
import theme from './theme';
import { AuthContext } from './context/AuthContext';

export const STUDENT = {
  id_no: '2023A7PS0001G',
  name: 'Student One',
  email: 'student@campus.edu',
  gender: 'male',
  user_type: 'user',
};

// A maintainer: operates the catalogue (approvals, enrolment, allocation).
export const ADMIN = { ...STUDENT, id_no: 'MAINT001', name: 'Maintainer', user_type: 'maintainer' };
// A developer: additionally owns the catalogue itself.
export const DEVELOPER = { ...STUDENT, id_no: 'DEV001', name: 'Dev Admin', user_type: 'developer' };

/**
 * Render a component inside the providers it expects, with auth already
 * satisfied so pages skip straight to their data-loading path.
 */
export function renderWithProviders(
  ui,
  { user = STUDENT, route = '/', path = null } = {}
) {
  const authValue = {
    user,
    loading: false,
    error: null,
    setError: () => {},
    login: jest.fn(),
    register: jest.fn(),
    logout: jest.fn(),
    updateProfile: jest.fn(),
    refreshAccessToken: jest.fn(),
    isAdmin: () => user?.user_type === 'developer' || user?.user_type === 'maintainer',
    isDeveloper: () => user?.user_type === 'developer',
  };

  return render(
    <ThemeProvider theme={theme}>
      <AuthContext.Provider value={authValue}>
        <MemoryRouter initialEntries={[route]}>
          {path ? (
            <Routes>
              <Route path={path} element={ui} />
            </Routes>
          ) : (
            ui
          )}
        </MemoryRouter>
      </AuthContext.Provider>
    </ThemeProvider>
  );
}

/** Realistic API payloads, matching what the Django serializers actually return. */
export const fixtures = {
  club: {
    name: 'Coding Club',
    type: 'Technical',
    description: 'Hackathons and open source.',
    members_count: 2,
    memberships: [
      {
        id: 1,
        role: 'leader',
        joined_date: '2026-01-10',
        club: { name: 'Coding Club', type: 'Technical', description: '', members_count: 2 },
        user: { id_no: '2023A7PS0001G', name: 'Student One', email: 'student@campus.edu', year: 4, user_type: 'user' },
      },
      {
        id: 2,
        role: 'member',
        joined_date: '2026-02-01',
        club: { name: 'Coding Club', type: 'Technical', description: '', members_count: 2 },
        user: { id_no: '2023A7PS0002G', name: 'Student Two', email: 'other@campus.edu', year: 4, user_type: 'user' },
      },
    ],
  },

  myClubs: [
    {
      id: 1,
      role: 'leader',
      joined_date: '2026-01-10',
      status: 'approved',
      club: { name: 'Coding Club', type: 'Technical', description: '', members_count: 2 },
    },
  ],

  // The same membership still awaiting a decision.
  myClubsPending: [
    {
      id: 1,
      role: 'member',
      joined_date: '2026-01-10',
      status: 'pending',
      club: { name: 'Coding Club', type: 'Technical', description: '', members_count: 2 },
    },
  ],

  event: {
    id: 7,
    name: 'Hackathon',
    club: { name: 'Coding Club', type: 'Technical', description: '', members_count: 2 },
    club_name: 'Coding Club',
    date_time: '2027-03-01T10:00:00Z',
    location: 'Lab 302',
    description: 'Build something in 24 hours.',
    is_past: false,
    participants_count: 1,
    created_at: '2026-01-01T00:00:00Z',
    participants: [
      {
        id: 11,
        attended: false,
        registered_at: '2026-02-02T00:00:00Z',
        user: { id_no: '2023A7PS0002G', name: 'Student Two', email: 'other@campus.edu', year: 4, user_type: 'user' },
      },
    ],
  },

  enrollments: [
    {
      id: 1,
      enrollment_date: '2026-01-05T00:00:00Z',
      status: 'approved',
      course: { course_id: 'CS F211', course_name: 'Data Structures', department: 'CS' },
    },
    // A course the student has applied for but is not enrolled in.
    {
      id: 2,
      enrollment_date: '2026-01-06T00:00:00Z',
      status: 'pending',
      course: { course_id: 'CS F372', course_name: 'Operating Systems', department: 'CS' },
    },
  ],

  myHostel: {
    id: 3,
    hostel_name: 'AH-1',
    location: 'BITS Pilani K K Birla Goa Campus',
    gender: 'boys',
    total_rooms: 40,
    rooms_count: 40,
    room_id: 5,
    room_number: '104',
    from_date: '2026-01-01',
  },

  hostels: [
    {
      id: 3,
      hostel_name: 'AH-1',
      location: 'BITS Pilani K K Birla Goa Campus',
      gender: 'boys',
      total_rooms: 40,
      rooms_count: 40,
    },
    {
      id: 4,
      hostel_name: 'CH-3',
      location: 'BITS Pilani K K Birla Goa Campus',
      gender: 'girls',
      total_rooms: 40,
      rooms_count: 40,
    },
    {
      id: 5,
      hostel_name: 'DH-1',
      location: 'BITS Pilani K K Birla Goa Campus',
      gender: 'boys',
      total_rooms: 40,
      rooms_count: 40,
    },
  ],

  clubs: [
    { name: 'Coding Club', type: 'Technical', description: 'Hackathons.', members_count: 2 },
    { name: 'Music Society', type: 'Cultural', description: 'Open mics.', members_count: 5 },
  ],

  events: [
    {
      id: 7,
      name: 'Hackathon',
      club: 'Coding Club',
      club_name: 'Coding Club',
      date_time: '2027-03-01T10:00:00Z',
      location: 'Lab 302',
      description: 'Build something.',
      is_past: false,
      participants_count: 1,
      created_at: '2026-01-01T00:00:00Z',
    },
  ],
};

/** A 404 shaped like axios throws it. */
export function notFound() {
  const error = new Error('Request failed with status code 404');
  error.response = { status: 404, data: { detail: 'Not found.' } };
  return error;
}
