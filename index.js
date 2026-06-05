import dotenv from 'dotenv';

dotenv.config();

const appName = process.env.APP_NAME || 'backend-app';
const port = process.env.PORT || 3000;

console.log(`${appName} is running on port ${port}`);
