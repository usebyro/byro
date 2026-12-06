import axiosInstance from "../utils/axios";

// Unified error handler
const handleApiError = (error) => {
  if (error.response) {
    const data = error.response.data;

    // Our API returns { error }, DRF returns { detail } or { field: ["msg", ...] }.
    // Show the sentence only, never the field names.
    const firstFieldMessage =
      data && typeof data === "object"
        ? Object.values(data)
            .flat()
            .find((v) => typeof v === "string")
        : null;
    const message =
      data?.error ||
      data?.message ||
      data?.detail ||
      firstFieldMessage ||
      "Something didn't work on our side. Try again in a minute.";

    throw Object.assign(new Error(message), { status: error.response.status });
  } else if (error.request) {
    // No answer at all: callers can tell a dropped connection from a real refusal.
    throw Object.assign(new Error("We couldn't reach Byro. Check your connection and try again."), { offline: true });
  } else {
    throw new Error("Something didn't work on our side. Try again in a minute.");
  }
};

const normalizeToken = (token) => {
  if (!token) return null;
  if (typeof token === "object") {
    // Handle backend response format: { access: "...", refresh: "..." }
    // Also handle other common formats
    token = token.access || token.access_token || token.accessToken || token.token || token?.idToken || "";
  }
  token = String(token).trim();
  if (!token) return null;
  return token.startsWith("Bearer ") ? token.slice(7).trim() : token;
};

const setAuthToken = (token) => {
  const t = normalizeToken(token);
  if (t) {
    localStorage.setItem("authToken", t);
    axiosInstance.defaults.headers.common["Authorization"] = `Bearer ${t}`;
  } else {
    localStorage.removeItem("authToken");
    delete axiosInstance.defaults.headers.common["Authorization"];
  }
};

const API = {
  // Set auth token
  setAuthToken,

  // ===== EVENTS =====
  createEvent: async (formData) => {
    try {
      // Ensure we're always using FormData for file uploads
      let body;
      if (formData instanceof FormData) {
        body = formData;
      } else {
        body = new FormData();
        Object.keys(formData || {}).forEach((key) => {
          const val = formData[key];
          if (val !== undefined && val !== null) {
            if (Array.isArray(val)) {
              val.forEach(v => body.append(key, v));
            } else {
              body.append(key, val);
            }
          }
        });
      }

      const response = await axiosInstance.post("events/", body);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  getEvent: async (slug) => {
    try {
      const response = await axiosInstance.get(`events/${slug}/`);
      return response.data;
    } catch (error) {
      if (error.response?.status === 404) {
        const err = new Error("Event not found");
        err.status = 404;
        throw err;
      }
      if (error.response?.data?.code === "event_suspended") {
        const err = new Error(error.response.data.error);
        err.status = 403;
        err.suspended = true;
        err.event = error.response.data;
        throw err;
      }
      throw handleApiError(error);
    }
  },

  getEventAttendees: async (slug, params = {}) => {
    try {
      const response = await axiosInstance.get(`events/${slug}/attendees/`, { params });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  getTicket: async (ticketId) => {
    try {
      const response = await axiosInstance.get(`tickets/${ticketId}/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  getTicketQrUrl: (ticketId) => `${axiosInstance.defaults.baseURL}tickets/${ticketId}/qr/`,

  getTicketCalendarUrl: (ticketId) => `${axiosInstance.defaults.baseURL}tickets/${ticketId}/calendar/`,

  getMyTicket: async (slug) => {
    try {
      const response = await axiosInstance.get(`events/${slug}/my_ticket/`);
      return response.data;
    } catch (error) {
      // 401 = not logged in, treat as not registered
      if (error.response?.status === 401 || error.response?.status === 403) {
        return { registered: false };
      }
      throw handleApiError(error);
    }
  },

  getEventBySlug: async (slug) => {
    try {
      const response = await axiosInstance.get(`events/${slug}/`);
      return response.data;
    } catch (error) {
      throw error;
    }
  },

  getEvents: async (params = {}) => {
    try {
      const response = await axiosInstance.get("events/", { params });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  getEventTiers: async (slug) => {
    try {
      const response = await axiosInstance.get(`events/${slug}/tiers/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // What cancelling the event would do (nothing changes), or its refund progress once cancelled.
  getCancelPreview: async (slug) => {
    try {
      const response = await axiosInstance.get(`events/${slug}/cancel/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Cancel the event. Buyers are told and refunds are recorded; a Byro admin sends the money.
  cancelEvent: async (slug, reason) => {
    try {
      const response = await axiosInstance.post(`events/${slug}/cancel/`, { reason });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  getEventRefunds: async (slug) => {
    try {
      const response = await axiosInstance.get(`events/${slug}/refunds/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  getFormQuestions: async (slug) => {
    try {
      const response = await axiosInstance.get(`events/${slug}/form-questions/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  /** Replace the event's whole question list: [{id?, question, question_type, options, required}] */
  saveFormQuestions: async (slug, questions) => {
    try {
      const response = await axiosInstance.put(`events/${slug}/form-questions/`, { questions });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  createTier: async (slug, tierData) => {
    try {
      const response = await axiosInstance.post(`events/${slug}/tiers/`, tierData);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Copy an event onto more dates (each date becomes its own event).
  repeatEvent: async (slug, dates) => {
    try {
      const response = await axiosInstance.post(`events/${slug}/repeat/`, { dates });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  updateTier: async (slug, tierId, tierData) => {
    try {
      const response = await axiosInstance.patch(`events/${slug}/tiers/${tierId}/`, tierData);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  deleteTier: async (slug, tierId) => {
    try {
      const response = await axiosInstance.delete(`events/${slug}/tiers/${tierId}/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  getPromoCodes: async (slug) => {
    try {
      const response = await axiosInstance.get(`events/${slug}/promo-codes/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  createPromoCode: async (slug, data) => {
    try {
      const response = await axiosInstance.post(`events/${slug}/promo-codes/`, data);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  updatePromoCode: async (slug, promoId, data) => {
    try {
      const response = await axiosInstance.patch(`events/${slug}/promo-codes/${promoId}/`, data);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  deletePromoCode: async (slug, promoId) => {
    try {
      await axiosInstance.delete(`events/${slug}/promo-codes/${promoId}/`);
    } catch (error) {
      throw handleApiError(error);
    }
  },

  getCategories: async () => {
    try {
      const response = await axiosInstance.get("events/categories/");
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  getLocations: async () => {
    try {
      const response = await axiosInstance.get("events/locations/");
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  getDashboard: async () => {
    try {
      const response = await axiosInstance.get("dashboard/");
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Every event you run (drafts too) with sold / seats / checked in / revenue per event.
  getDashboardEvents: async () => {
    try {
      const response = await axiosInstance.get("dashboard/events/");
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // range: "week" | "3m" | "6m" | "12m" (default "12m") — only affects the
  // revenue chart series (monthly_revenue); everything else in the response
  // is unaffected.
  getDashboardAnalytics: async (range) => {
    try {
      const response = await axiosInstance.get("dashboard/analytics/", {
        params: range ? { range } : undefined,
      });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Everything the dashboard Overview shows for one period: "7d" | "30d" | "all".
  getDashboardOverview: async (period = "30d") => {
    try {
      const response = await axiosInstance.get("dashboard/overview/", { params: { period } });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Register for an event
  registerEvent: async (eventSlug, userData) => {
    try {
      const response = await axiosInstance.post(
        `events/${eventSlug}/register/`,
        {
          name: userData.name,
          email: userData.email
        }
      );
      return response.data;
    } catch (error) {
      if (error.response?.status === 404) {
        throw new Error('Event not found');
      } else if (error.response?.status === 400) {
        throw new Error(error.response.data?.message || 'Invalid registration data');
      }
      throw handleApiError(error);
    }
  },

  deleteEvent: async (slug) => {
    try {
      const response = await axiosInstance.delete(`events/${slug}/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Update an event (PATCH = partial update, no need to send all fields)
  updateEvent: async (slug, formData) => {
    try {
      const response = await axiosInstance.patch(`events/${slug}/`, formData);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  checkInAttendee: async (slug, emailOrToken) => {
    try {
      const body = emailOrToken.includes("@")
        ? { email: emailOrToken }
        : { qr_token: emailOrToken };
      const response = await axiosInstance.post(`events/${slug}/checkin/`, body);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // role: "manager" (run the event) or "checkin" (guest list and check-in only)
  addCohost: async (slug, email, role = "manager") => {
    try {
      const response = await axiosInstance.post(`events/${slug}/add_cohost/`, { email, role });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  updateCohost: async (slug, cohostId, role) => {
    try {
      const response = await axiosInstance.patch(`events/${slug}/update_cohost/`, {
        cohost_id: cohostId,
        role,
      });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  removeCohost: async (slug, cohostId) => {
    try {
      const response = await axiosInstance.delete(`events/${slug}/remove_cohost/`, {
        data: { cohost_id: cohostId },
      });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Dashboard event page: revenue per ticket type and followers from this event (money is owner only).
  getDashEventSummary: async (slug) => {
    try {
      const response = await axiosInstance.get(`dashboard/events/${slug}/summary/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // One guest's order (reference, size, paid and net) and how many of your events they've been to.
  getDashEventGuest: async (slug, ticketId) => {
    try {
      const response = await axiosInstance.get(`dashboard/events/${slug}/guests/${ticketId}/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  resendCohostInvite: async (slug, cohostId) => {
    try {
      const response = await axiosInstance.post(`dashboard/events/${slug}/cohosts/${cohostId}/resend/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Tickets
  transferTicket: async (ticketId, transferData) => {
    try {
      const response = await axiosInstance.post(
        `tickets/${ticketId}/transfer/`,
        transferData
      );
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // What the accept page shows, then the accept itself. The key in the link is the only credential.
  getTransfer: async (key) => {
    try {
      const response = await axiosInstance.get(`transfers/${key}/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  acceptTransfer: async (key) => {
    try {
      const response = await axiosInstance.post(`transfers/${key}/accept/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  cancelRegistration: async (ticketId) => {
    try {
      const response = await axiosInstance.delete(`tickets/${ticketId}/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Privy Authentication
  /**
   * Authenticate user with Privy token
   * Backend will verify the Privy token and create/update user
   * @param {string} privyAccessToken - The Privy access token
   * @param {string} email - Optional email to avoid Privy API call
   * @returns {Promise} Backend JWT tokens and user data
   */
  authenticateWithPrivy: async (privyAccessToken, email = null) => {
    try {
      const payload = {
        privy_access_token: privyAccessToken,
        token: privyAccessToken, // Fallback field name
      };

      if (email) {
        payload.email = email;
      }

      const response = await axiosInstance.post("auth/privy/", payload, {
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        }
      });
      return response.data;
    } catch (error) {
      if (error.response?.status === 401) {
        throw new Error(error.response.data?.error || "Authentication failed");
      } else if (error.response?.status === 400) {
        throw new Error(error.response.data?.error || "Invalid token");
      }
      throw handleApiError(error);
    }
  },

  // Look up a promo code's discount for display before checkout; the charge
  // itself re-validates the code server-side in initializePayment.
  validatePromoCode: async (eventSlug, code) => {
    const response = await axiosInstance.post(`events/${eventSlug}/validate-promo/`, { code });
    return response.data;
  },

  // ===== PAYMENTS =====
  initializePayment: async ({ event_slug, customer_email, customer_name, customer_phone, quantity = 1, tier_id, attendees, promo_code, turnstile_token, form_answers, follow_organizer, marketing_consent }) => {
    try {
      const body = { event_slug, customer_email, customer_name, quantity };
      if (customer_phone && customer_phone.trim()) body.customer_phone = customer_phone.trim();
      if (follow_organizer === false) body.follow_organizer = false;
      if (marketing_consent === true) body.marketing_consent = true;
      if (Array.isArray(form_answers) && form_answers.length > 0) body.form_answers = form_answers;
      if (tier_id !== undefined && tier_id !== null) body.tier_id = tier_id;
      if (Array.isArray(attendees) && attendees.length > 0) body.attendees = attendees;
      if (promo_code) body.promo_code = promo_code;
      if (turnstile_token) body.turnstile_token = turnstile_token;
      const response = await axiosInstance.post("payments/initialize/", body);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  verifyPayment: async (reference) => {
    try {
      const response = await axiosInstance.get(`payments/verify/${reference}/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Newsletter (Brevo, via backend)
  // Byro's service fee: { default_percent, my_percent? } (my_percent when signed in).
  getFeeInfo: async () => {
    try {
      const response = await axiosInstance.get("settings/fees/");
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Flag an event or community page to Byro. payload: {target, slug|handle, reason, details?, email?}
  sendReport: async (payload) => {
    try {
      const response = await axiosInstance.post("reports/", payload);
      return response.data;
    } catch (error) {
      const message = error.response?.data?.error;
      if (message) throw new Error(message);
      if (error.response?.status === 429) throw new Error("Too many reports from here. Try again later.");
      throw handleApiError(error);
    }
  },

  // The page behind the link in the confirmation email. The token is the credential.
  getNewsletterLink: async (token) => (await axiosInstance.get(`newsletter/confirm/${token}/`)).data,
  confirmNewsletter: async (token) => (await axiosInstance.post(`newsletter/confirm/${token}/`)).data,
  resendNewsletter: async (token) => (await axiosInstance.post(`newsletter/resend/${token}/`)).data,

  subscribeNewsletter: async (email, extra = {}) => {
    try {
      // `extra` can carry first_name, last_name and the hidden `website` honeypot field.
      const response = await axiosInstance.post("newsletter/subscribe/", { email, ...extra });
      return response.data;
    } catch (error) {
      const message = error.response?.data?.error;
      if (message) throw new Error(message);
      throw handleApiError(error);
    }
  },

  // Waitlist
  joinWaitlist: async (data) => {
    try {
      const response = await axiosInstance.post("waitlist/", {
        email: data.email,
        source: "website"
      }, {
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json'
        }
      });
      return response.data;
    } catch (error) {
      if (error.response?.status === 400) {
        const errorMessage = error.response.data?.message || "Invalid email format";
        throw new Error(errorMessage);
      }
      throw handleApiError(error);
    }
  },

  // ===== PROFILE =====
  getProfile: async () => {
    try {
      const response = await axiosInstance.get("profile/me/");
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  updateProfile: async (profileData) => {
    try {
      const response = await axiosInstance.patch("profile/me/", profileData);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  removeAvatar: async () => {
    try {
      const response = await axiosInstance.delete("profile/me/avatar/");
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  uploadAvatar: async (file) => {
    try {
      const body = new FormData();
      body.append("avatar", file);
      const response = await axiosInstance.post("profile/me/avatar/", body, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  uploadCoverImage: async (file) => {
    try {
      const body = new FormData();
      body.append("cover_image", file);
      const response = await axiosInstance.post("profile/me/cover-image/", body, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Follow / unfollow an organiser's community page. Both are idempotent.
  followProfile: async (handle) => {
    try {
      const response = await axiosInstance.post(`profile/${encodeURIComponent(handle)}/follow/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  unfollowProfile: async (handle) => {
    try {
      const response = await axiosInstance.delete(`profile/${encodeURIComponent(handle)}/follow/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Public directory of organiser communities: ?q, category, sort, page, page_size.
  getCommunities: async (params = {}) => {
    try {
      const response = await axiosInstance.get("communities/", { params });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Followers, attendance, regulars and repeat rate for the signed-in organiser.
  getCommunityStats: async () => {
    try {
      const response = await axiosInstance.get("dashboard/community/");
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Dashboard > Community: headline numbers, new followers per week/month (range: 12w | 6m | 12m) and the events that grew it.
  getCommunitySummary: async (range = "12w") => {
    try {
      const response = await axiosInstance.get("dashboard/community/summary/", { params: { range } });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Followers and attendees, 25 a page. params: {filter: all | regular | new | follower, q, page}
  getCommunityMembers: async (params = {}) => {
    try {
      const response = await axiosInstance.get("dashboard/community/members/", { params });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // The same people as a CSV file (a Blob). params: {filter, q}
  exportCommunityMembers: async (params = {}) => {
    try {
      const response = await axiosInstance.get("dashboard/community/members/", {
        params: { ...params, export: "csv" },
        responseType: "blob",
      });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Messages: audience sizes, the weekly allowance and what was sent. POST sends (or, with test, previews to yourself).
  getMessages: async () => {
    try {
      const response = await axiosInstance.get("dashboard/messages/");
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  cancelScheduledMessage: async (id) => {
    try {
      const response = await axiosInstance.delete(`dashboard/messages/${id}/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  sendMessage: async (payload) => {
    try {
      const response = await axiosInstance.post("dashboard/messages/", payload);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // The organiser's notification bell.
  getNotifications: async () => {
    try {
      const response = await axiosInstance.get("notifications/");
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // The person's notification choices: { muted: [...kinds], sale_email, merch_email ("every"|"daily"|"off"), byro_picks }.
  getNotificationSettings: async () => {
    try {
      const response = await axiosInstance.get("notifications/settings/");
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Send only what changed: { muted }, { sale_email }, { merch_email } or { byro_picks }.
  updateNotificationSettings: async (changes) => {
    try {
      const response = await axiosInstance.patch("notifications/settings/", changes);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // ===== SETTINGS: TEAM =====
  getTeam: async () => {
    try {
      return (await axiosInstance.get("team/")).data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  inviteTeamMember: async (email, role) => {
    try {
      return (await axiosInstance.post("team/", { email, role })).data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  updateTeamMember: async (id, role) => {
    try {
      return (await axiosInstance.patch(`team/${id}/`, { role })).data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  removeTeamMember: async (id) => {
    try {
      return (await axiosInstance.delete(`team/${id}/`)).data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // ===== SETTINGS: ACCOUNT AND PRIVACY =====
  getAccount: async () => {
    try {
      return (await axiosInstance.get("account/")).data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  updateAccount: async (changes) => {
    try {
      return (await axiosInstance.patch("account/", changes)).data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  getSessions: async () => {
    try {
      return (await axiosInstance.get("account/sessions/")).data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  signOutSession: async (id) => {
    try {
      return (await axiosInstance.delete(`account/sessions/${encodeURIComponent(id)}/`)).data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  signOutOtherSessions: async () => {
    try {
      return (await axiosInstance.post("account/sessions/sign-out-others/")).data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // Plain reasons the account can't be deleted yet; an empty list means it can.
  getDeleteBlockers: async () => {
    try {
      return (await axiosInstance.get("account/delete/")).data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  deleteAccount: async (confirmEmail) => {
    try {
      return (await axiosInstance.post("account/delete/", { confirm_email: confirmEmail })).data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  getPrivacy: async () => {
    try {
      return (await axiosInstance.get("account/privacy/")).data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  updatePrivacy: async (changes) => {
    try {
      return (await axiosInstance.patch("account/privacy/", changes)).data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  requestDataExport: async () => {
    try {
      return (await axiosInstance.post("account/data-export/")).data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // The zip behind the emailed link, as a Blob.
  downloadDataExport: async (token) => {
    try {
      return (await axiosInstance.get("account/data-export/download/", { params: { t: token }, responseType: "blob" })).data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  markNotificationsRead: async (ids) => {
    try {
      const response = await axiosInstance.post("notifications/read/", ids ? { ids } : {});
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // A public link to one of your stamps: { token, url }. Asking again returns the same link.
  shareStamp: async (stampId) => {
    try {
      const response = await axiosInstance.post(`stamps/${stampId}/share/`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // The signed-in user's passport of stamps.
  getMyStamps: async () => {
    try {
      const response = await axiosInstance.get("stamps/");
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  // The unfollow link in a follower email. No sign-in needed.
  unfollowByToken: async (token) => {
    try {
      const response = await axiosInstance.post("community/unfollow/", { token });
      return response.data;
    } catch (error) {
      const message = error.response?.data?.error;
      if (message) throw new Error(message);
      throw handleApiError(error);
    }
  },

  getPublicProfile: async (handle) => {
    try {
      const response = await axiosInstance.get(`profile/${handle}/`);
      return response.data;
    } catch (error) {
      if (error.response?.status === 404) {
        const err = new Error("Profile not found");
        err.status = 404;
        throw err;
      }
      throw handleApiError(error);
    }
  },

  // ===== PAYOUTS =====
  getPayouts: async () => {
    try {
      const response = await axiosInstance.get("payouts/");
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  getPayoutBalance: async () => {
    try {
      const response = await axiosInstance.get("payouts/balance/");
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  createPayout: async (payoutData) => {
    try {
      const response = await axiosInstance.post("payouts/", payoutData);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  getBanks: async (country = "nigeria") => {
    try {
      const response = await axiosInstance.get("banks/", { params: { country } });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

  resolveAccount: async (accountNumber, bankCode) => {
    try {
      const response = await axiosInstance.get("banks/resolve-account/", {
        params: { account_number: accountNumber, bank_code: bankCode },
      });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },

};

export default API;

