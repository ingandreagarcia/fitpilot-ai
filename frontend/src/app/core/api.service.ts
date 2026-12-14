import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { CreatePlanRequest, PlanResponse } from './models';

const DEFAULT_API_BASE_URL = 'http://localhost:8000';

export function resolveApiBaseUrl(rawUrl?: string | null): string {
  const normalized = (rawUrl ?? '').trim().replace(/\/+$/, '');
  return normalized || DEFAULT_API_BASE_URL;
}

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = resolveApiBaseUrl(
    (window as unknown as { __FITPILOT_API_URL__?: string }).__FITPILOT_API_URL__
  );

  getDemoProfile(): Observable<CreatePlanRequest> {
    return this.http.get<CreatePlanRequest>(`${this.baseUrl}/demo-profile`);
  }

  createPlan(payload: CreatePlanRequest): Observable<PlanResponse> {
    return this.http.post<PlanResponse>(`${this.baseUrl}/plans`, payload);
  }
}
