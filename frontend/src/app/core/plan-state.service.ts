import { Injectable, signal } from '@angular/core';
import { PlanResponse } from './models';

@Injectable({ providedIn: 'root' })
export class PlanStateService {
  readonly currentPlan = signal<PlanResponse | null>(null);
  readonly loading = signal<boolean>(false);
  readonly errorMessage = signal<string | null>(null);

  setPlan(plan: PlanResponse): void {
    this.currentPlan.set(plan);
    this.errorMessage.set(null);
  }

  setLoading(isLoading: boolean): void {
    this.loading.set(isLoading);
  }

  setError(message: string | null): void {
    this.errorMessage.set(message);
  }

  clear(): void {
    this.currentPlan.set(null);
    this.errorMessage.set(null);
  }
}
