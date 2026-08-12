import api from './api';

// Course service functions for API calls
const courseService = {
  // Get all courses
  getAllCourses: async () => {
    return api.get('/courses/');
  },
  
  // Get course by ID
  getCourseById: async (id) => {
    return api.get(`/courses/${id}/`);
  },
  
  // Get course students
  getCourseStudents: async (id) => {
    return api.get(`/courses/${id}/students/`);
  },
  
  // Create course (admin only)
  createCourse: async (courseData) => {
    return api.post('/courses/', courseData);
  },
  
  // Update course (admin only)
  updateCourse: async (id, courseData) => {
    return api.put(`/courses/${id}/`, courseData);
  },
  
  // Delete course (admin only)
  deleteCourse: async (id) => {
    return api.delete(`/courses/${id}/`);
  },
  
  // Enroll current user in course
  enrollInCourse: async (id) => {
    return api.post(`/courses/${id}/enroll/`);
  },
  
  // Unenroll current user from course
  unenrollFromCourse: async (id) => {
    return api.post(`/courses/${id}/unenroll/`);
  },
  
  // Bulk enroll students in a course (admin only)
  bulkEnrollInCourse: async (id, userIds) => {
    return api.post(`/courses/${id}/bulk_enroll/`, { user_ids: userIds });
  },
  
  // Bulk unenroll students from a course (admin only)
  bulkUnenrollFromCourse: async (id, userIds) => {
    return api.post(`/courses/${id}/bulk_unenroll/`, { user_ids: userIds });
  },
  
  // Get all enrollments
  getAllEnrollments: async (params = {}) => {
    return api.get('/enrollments/', { params });
  },

  // Course applications awaiting an admin decision.
  getPendingEnrollments: async () => {
    return api.get('/enrollments/pending/');
  },

  approveEnrollment: async (id) => {
    return api.post(`/enrollments/${id}/approve/`);
  },

  rejectEnrollment: async (id) => {
    return api.post(`/enrollments/${id}/reject/`);
  },
  
  // Create enrollment (admin only)
  createEnrollment: async (enrollmentData) => {
    return api.post('/enrollments/', enrollmentData);
  },
  
  // Delete enrollment (admin only)
  deleteEnrollment: async (id) => {
    return api.delete(`/enrollments/${id}/`);
  },
};

export default courseService;