import { Routes } from '@angular/router';
import { ProfileFormComponent } from './features/profile-form/profile-form.component';
import { PlanViewComponent } from './features/plan-view/plan-view.component';

export const routes: Routes = [
  { path: '', component: ProfileFormComponent },
  { path: 'plan', component: PlanViewComponent },
  { path: '**', redirectTo: '' },
];
