export const bookingMetadataSchema = {
  parse(val) {
    if (!val || typeof val !== "object") return {};
    return val;
  },
};
