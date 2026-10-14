import Header from "@/components/header/Header";
import { PriceStreamProvider } from "@/components/watchlist/PriceStreamProvider";
import WatchlistPanel from "@/components/watchlist/WatchlistPanel";

export default function Home() {
  return (
    <PriceStreamProvider>
      <Header />
      <WatchlistPanel />
    </PriceStreamProvider>
  );
}
