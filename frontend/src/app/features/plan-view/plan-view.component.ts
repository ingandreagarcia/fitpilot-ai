import { Component, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { PlanStateService } from '../../core/plan-state.service';

@Component({
  selector: 'app-plan-view',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './plan-view.component.html',
  styleUrl: './plan-view.component.css',
})
export class PlanViewComponent {
  readonly state = inject(PlanStateService);
  private readonly router = inject(Router);
  readonly selectedWeek = signal<number>(1);

  readonly activeWeek = computed(() => {
    const plan = this.state.currentPlan();
    if (!plan || plan.semanas.length === 0) return null;
    return plan.semanas.find((s) => s.numero_semana === this.selectedWeek()) ?? plan.semanas[0];
  });

  selectWeek(numeroSemana: number): void {
    this.selectedWeek.set(numeroSemana);
  }

  goBack(): void {
    this.selectedWeek.set(1);
    this.router.navigate(['/']);
  }
}
