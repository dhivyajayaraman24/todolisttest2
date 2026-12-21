import { resetSeedDatabase } from './helpers';

export default async function globalSetup() {
  resetSeedDatabase();
}
