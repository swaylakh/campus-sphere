import api from '../api';

/**
 * Regression: the response interceptor read error.response.status without
 * guarding it. For any network-level failure (server down, CORS, timeout)
 * error.response is undefined, so the interceptor itself threw
 * "Cannot read properties of undefined" and masked the real error.
 */
describe('api response interceptor', () => {
  const rejectedHandler = () => {
    const handlers = api.interceptors.response.handlers.filter(Boolean);
    return handlers[handlers.length - 1].rejected;
  };

  it('passes through network errors that have no response', async () => {
    const networkError = new Error('Network Error');
    networkError.config = { url: '/courses/' };

    await expect(rejectedHandler()(networkError)).rejects.toBe(networkError);
  });

  it('passes through errors with no config', async () => {
    const weirdError = new Error('Aborted');

    await expect(rejectedHandler()(weirdError)).rejects.toBe(weirdError);
  });

  it('passes through non-401 responses untouched', async () => {
    const serverError = new Error('Server Error');
    serverError.config = { url: '/courses/' };
    serverError.response = { status: 500, data: {} };

    await expect(rejectedHandler()(serverError)).rejects.toBe(serverError);
  });

  it('gives up on a 401 when there is no refresh token', async () => {
    localStorage.clear();
    const unauthorised = new Error('Unauthorized');
    unauthorised.config = { url: '/courses/', headers: {} };
    unauthorised.response = { status: 401, data: {} };

    await expect(rejectedHandler()(unauthorised)).rejects.toBe(unauthorised);
  });
});
