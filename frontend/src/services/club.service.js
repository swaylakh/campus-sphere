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

  // Update club (admin only)
  updateClub: async (name, clubData) => {
    return api.put(`/clubs/${name}/`, clubData);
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