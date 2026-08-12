import api from './api';

const eventService = {
  // Get all events. Pass { include_past: true } to include finished events,
  // or from_date / to_date / club to narrow the range.
  getAllEvents: async (params = {}) => {
    return api.get('/events/', { params });
  },

  // Get event by ID
  getEventById: async (id) => {
    return api.get(`/events/${id}/`);
  },

  // Create event (club members and admins)
  createEvent: async (eventData) => {
    return api.post('/events/', eventData);
  },

  // Update event (club members and admins)
  updateEvent: async (id, eventData) => {
    return api.put(`/events/${id}/`, eventData);
  },

  // Partially update an event
  patchEvent: async (id, eventData) => {
    return api.patch(`/events/${id}/`, eventData);
  },

  // Delete event (club members and admins)
  deleteEvent: async (id) => {
    return api.delete(`/events/${id}/`);
  },

  // Get events for a club. The backend filters on club NAME (the Club primary
  // key); the old `club_id` parameter was silently ignored and returned every
  // event in the database.
  getEventsByClub: async (clubName) => {
    return api.get('/events/', { params: { club: clubName } });
  },

  // Get the participants of an event
  getEventAttendees: async (id) => {
    return api.get(`/events/${id}/participants/`);
  },

  // Register the current user for an event
  registerForEvent: async (id) => {
    return api.post(`/events/${id}/register/`);
  },

  // Unregister the current user from an event
  unregisterFromEvent: async (id) => {
    return api.post(`/events/${id}/unregister/`);
  },

  // Events the current user is registered for
  getMyEvents: async () => {
    return api.get('/event-participations/my_events/');
  },

  // Mark a participant as having attended (club members and admins)
  setAttendance: async (participationId, attended) => {
    return api.patch(`/event-participations/${participationId}/`, { attended });
  },
};

export default eventService;
