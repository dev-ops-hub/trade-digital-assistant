import MainChart from "../components/chart/MainChart";
import { SelectedTickerProvider } from "../components/chart/SelectedTickerProvider";
import ChatPanel from "../components/chat/ChatPanel";
import Disclaimer from "../components/disclaimer/Disclaimer";
import Header from "../components/header/Header";
import Heatmap from "../components/heatmap/Heatmap";
import PnlChart from "../components/pnlchart/PnlChart";
import { PortfolioDataProvider } from "../components/positions/PortfolioDataProvider";
import PositionsTable from "../components/positions/PositionsTable";
import TradeBar from "../components/tradebar/TradeBar";
import { PriceStreamProvider } from "../components/watchlist/PriceStreamProvider";
import WatchlistPanel from "../components/watchlist/WatchlistPanel";

export default function Home() {
  return (
    <PriceStreamProvider>
      <SelectedTickerProvider>
        <PortfolioDataProvider>
          <div data-testid="shell" className="grid grid-cols-12 gap-4 pb-14">
            <div data-testid="shell-header" className="col-span-12">
              <Header />
            </div>
            <div data-testid="shell-watchlist" className="col-span-12 lg:col-span-4 min-w-0 px-4 lg:pr-0">
              <WatchlistPanel />
            </div>
            <div data-testid="shell-main" className="col-span-12 lg:col-span-8 min-w-0 px-4 lg:pl-0 flex flex-col gap-4">
              <MainChart />
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <Heatmap />
                <PnlChart />
              </div>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <PositionsTable />
                <TradeBar />
              </div>
            </div>
            <div data-testid="shell-footer" className="col-span-12">
              <Disclaimer />
            </div>
          </div>
          <ChatPanel />
        </PortfolioDataProvider>
      </SelectedTickerProvider>
    </PriceStreamProvider>
  );
}
