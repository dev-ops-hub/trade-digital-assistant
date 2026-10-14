"use client";

import { formatChangePct, formatMoney, formatQuantity, NO_VALUE } from "./format";
import { usePortfolioData } from "./PortfolioDataProvider";

export default function PositionsTable() {
  const { data } = usePortfolioData();
  const positions = data?.positions ?? [];

  return (
    <section className="card bg-base-200 border border-base-300" aria-labelledby="positions-title">
      <div className="card-body gap-2 p-3">
        <h2
          id="positions-title"
          className="card-title text-xs uppercase tracking-wider text-base-content/70"
        >
          Positions
        </h2>
        {positions.length === 0 ? (
          <p className="text-sm text-base-content/70" data-testid="positions-empty">
            No open positions yet. Buy a ticker to see your holdings.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="table table-xs" data-testid="positions-table">
              <thead>
                <tr>
                  <th scope="col">Ticker</th>
                  <th scope="col" className="text-right">Qty</th>
                  <th scope="col" className="text-right">Avg cost</th>
                  <th scope="col" className="text-right">Price</th>
                  <th scope="col" className="text-right">Unrealized P&amp;L</th>
                  <th scope="col" className="text-right">% change</th>
                </tr>
              </thead>
              <tbody>
                {positions.map((p) => {
                  const priced = p.current_price !== undefined;
                  return (
                    <tr key={p.ticker} data-testid={`positions-row-${p.ticker}`}>
                      <th scope="row" className="font-mono">{p.ticker}</th>
                      <td className="text-right tabular-nums" data-testid={`positions-qty-${p.ticker}`}>
                        {formatQuantity(p.quantity)}
                      </td>
                      <td className="text-right tabular-nums" data-testid={`positions-avgcost-${p.ticker}`}>
                        {formatMoney(p.avg_cost)}
                      </td>
                      <td className="text-right tabular-nums" data-testid={`positions-price-${p.ticker}`}>
                        {p.current_price !== undefined ? formatMoney(p.current_price) : NO_VALUE}
                      </td>
                      <td className="text-right tabular-nums" data-testid={`positions-pnl-${p.ticker}`}>
                        {p.unrealized_pnl !== undefined ? formatMoney(p.unrealized_pnl) : NO_VALUE}
                      </td>
                      <td className="text-right tabular-nums" data-testid={`positions-pct-${p.ticker}`}>
                        {priced ? formatChangePct(p.current_price as number, p.avg_cost) : NO_VALUE}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
