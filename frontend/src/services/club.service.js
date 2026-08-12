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

  // Get user's club memberships
  getUserClubs: async () => {
    return api.get('/club-memberships/my_clubs/');
  }
};

export default clubService;