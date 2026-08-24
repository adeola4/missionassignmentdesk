import './globals.css';

export const metadata = {
  title: 'TAN Mission HQ',
  description: 'Real-time mission tracker for TAN operations',
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
