import { FileSpreadsheet, LayoutGrid, MapPin } from 'lucide-react';
import { NavLink } from 'react-router-dom';
import type { LocationItem } from '../types/reconciliation';

interface SidebarProps {
  selectedOrgId: string;
  locations: LocationItem[];
}

export function Sidebar({ selectedOrgId, locations }: SidebarProps) {
  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors whitespace-nowrap ${
      isActive
        ? 'bg-slate-900 text-white'
        : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
    }`;

  return (
    <aside className="w-full shrink-0 border-b border-slate-200 bg-white lg:w-64 lg:border-b-0 lg:border-r">
      <div className="flex h-16 items-center border-b border-slate-200 px-5">
        <span className="font-display text-base font-bold tracking-tight text-slate-900 whitespace-nowrap">
          ADOSX Reconcile
        </span>
      </div>

      <div className="p-4 space-y-6">
        <nav className="flex gap-2 lg:flex-col lg:gap-1" aria-label="Primary navigation">
          <NavLink to="/" end className={linkClass}>
            <LayoutGrid className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>Reconciliation</span>
          </NavLink>
          <NavLink to="/imports" className={linkClass}>
            <FileSpreadsheet className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>CSV Imports</span>
          </NavLink>
        </nav>

        <div className="hidden border-t border-slate-200 pt-5 lg:block">
          <p className="text-xs font-semibold text-slate-500">
            Mapped Locations · {selectedOrgId}
          </p>
          {locations.length === 0 ? (
            <p className="mt-2 text-xs text-slate-400">
              No locations imported for {selectedOrgId}.
            </p>
          ) : (
            <ul className="mt-2.5 space-y-2">
              {locations.map((loc) => (
                <li key={loc.location_id} className="flex items-start gap-2 text-xs">
                  <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400" aria-hidden="true" />
                  <div className="min-w-0">
                    <p className="truncate font-medium text-slate-800">{loc.location_name}</p>
                    <p className="font-mono-tabular text-[11px] text-slate-500">
                      {loc.location_id}
                    </p>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </aside>
  );
}
