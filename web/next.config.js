module.exports = {
  devIndicators: false,
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination:
          (process.env.API_INTERNAL || "http://127.0.0.1:8000") + "/:path*",
      },
    ];
  },
};
