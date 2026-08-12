import api from './api';

// Club service functions for API calls
const clubService = {
  // Get all clubs
  getAllClubs: async () => {
    return api.get('/clubs/');
  },

  // Get club by name
  getClubByName: async (name) => {
    return api.get(`/clubs/${name}/`);
  },

  // Get club members
  getClubMembers: async (name) => {
    return api.get(`/clubs/${name}/members/`);
  },

  // Create club (admin only)
  createClub: async (clubData) => {
    return api.post('/clubs/', clubData);
  },

  // Update club (club leaders and admins). PATCH rather than PUT so callers can
  // send only the fields they changed -- `name` is the primary key, and a PUT
  // that omitted it would fail validation while one that renamed it would
  // insert a second club row.
  updateClub: async (name, clubData) => {
    return api.patch(`/clubs/${name}/`, clubData);
  },

  // Delete club (admin only)
  deleteClub: async (name) => {
    return api.delete(`/clubs/${name}/`);
  },

  // Join a club
  joinClub: async (name) => {
    return api.post(`/clubs/${name}/join/`);
  },

  // Leave a club
  leaveClub: async (name) => {
    return api.post(`/clubs/${name}/leave/`);
  },

  // Add member to a club
  addMember: async (clubName, userId) => {
    return api.post(`/clubs/${clubName}/members/`, { user_id: userId });
  },

  // Get user's club memberships (includes pending applications)
  getUserClubs: async () => {
    return api.get('/club-memberships/my_clubs/');
  },

  // Join requests for a club, for its leader to decide on
  getClubRequests: async (name) => {
    return api.get(`/clubs/${name}/requests/`);
  },

  // Every pending request across the clubs the current user runs
  getPendingRequests: async () => {
    return api.get('/club-memberships/pending/');
  },

  approveMembership: async (id) => {
    return api.post(`/club-memberships/${id}/approve/`);
  },

  rejectMembership: async (id) => {
    return api.post(`/club-memberships/${id}/reject/`);
  },

  // Hand leadership to another approved member; the outgoing leader stays on
  // as an ordinary member.
  transferLeadership: async (name, userId) => {
    return api.post(`/clubs/${name}/transfer_leadership/`, { user_id: userId });
  }
};

export default clubService;