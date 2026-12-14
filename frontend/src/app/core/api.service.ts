import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { CreatePlanRequest, PlanResponse } from './models';

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl =
    (window as unknown as { __FITPILOT_API_URL__?: string }).__FITPILOT_API_URL__ ??
    'http://localhost:8000';

  getDemoProfile(): Observable<CreatePlanRequest> {
    return this.http.get<CreatePlanRequest>(`${this.baseUrl}/demo-profile`);
  }

  createPlan(payload: CreatePlanRequest): Observable<PlanResponse> {
    return this.http.post<PlanResponse>(`${this.baseUrl}/plans`, payload);
  }
}
