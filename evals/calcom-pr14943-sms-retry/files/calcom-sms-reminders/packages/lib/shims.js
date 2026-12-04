export function dayjs(input) {
  const base = input ? new Date(input) : new Date();
  return {
    toISOString() {
      return base.toISOString();
    },
    add(amount, unit) {
      const next = new Date(base.getTime());
      if (unit === "day" || unit === "days") {
        next.setUTCDate(next.getUTCDate() + amount);
      }
      return dayjs(next);
    },
    tz() {
      return this;
    },
  };
}

export function getCalEventResponses() {
  return { responses: {} };
}

export async function getBookerBaseUrl() {
  return "https://cal.example.com";
}

export function defaultHandler(methods) {
  return async function routeHandler(req, res) {
    const method = (req.method || "POST").toUpperCase();
    const entry = methods[method];
    if (!entry) {
      res.status(405).json({ message: "Method not allowed" });
      return;
    }
    const mod = await entry;
    return mod.default(req, res);
  };
}

export function getTimeFormatStringFromUserTimeFormat() {
  return "HH:mm";
}

export function getSenderId(sendTo, sender) {
  return sender || "Cal.com";
}

export const select = {
  id: true,
  bookingUid: true,
  method: true,
  scheduledDate: true,
  referenceId: true,
  scheduled: true,
  workflowStepId: true,
  workflowStep: true,
  booking: true,
};

export function customTemplate(body) {
  return { text: body };
}

export function smsReminderTemplate(_isEditing, _action, _tf, startIso, title) {
  return `Reminder: ${title} at ${startIso}`;
}

let twilioBehavior = async () => ({ sid: "SM_DEFAULT_001" });

export const twilio = {
  __setScheduleSMS(fn) {
    twilioBehavior = fn;
  },
  __reset() {
    twilioBehavior = async () => ({ sid: "SM_DEFAULT_001" });
  },
  async scheduleSMS(sendTo, message, scheduledDate, senderID, userId, teamId) {
    return twilioBehavior(sendTo, message, scheduledDate, senderID, userId, teamId);
  },
};
