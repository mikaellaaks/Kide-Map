import { useEffect } from 'react';
import { useEvents } from './hooks/useEvents';

export default function App() {
  const { data: events, isLoading, isError, error } = useEvents();

  useEffect(() => {
    if (events) {
      console.log('✅ Successfully fetched events:', events);
      console.log(`📊 Total events count: ${events.length}`);
      
      if (events.length > 0) {
        console.log('📌 Sample Event Object:', events[0]);
      }
    }
  }, [events]);

  if (isLoading) {
    return (
      <div style={{ padding: '20px', fontFamily: 'sans-serif' }}>
        ⌛ Fetching events from backend... Check developer tools console (F12).
      </div>
    );
  }

  if (isError) {
    console.error('❌ Error fetching events:', error);
    return (
      <div style={{ padding: '20px', color: 'red', fontFamily: 'sans-serif' }}>
        🚨 Failed to load events: {error.message}
      </div>
    );
  }

  return (
    <div style={{ padding: '20px', fontFamily: 'sans-serif' }}>
      <h1>Kide.app Event Map Test</h1>
      <p>Successfully loaded {events?.length ?? 0} events. Open browser console (F12) to inspect!</p>
    </div>
  );
}