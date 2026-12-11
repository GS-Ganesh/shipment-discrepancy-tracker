# Make.com scenario

These are build instructions, not an exported blueprint. Every ID is a placeholder.

1. **Schedule:** once a day, early enough to finish before the morning shift
2. **Get the checkpoint:** read the last successful run time from a data store. If it is empty, use 90 days ago.
3. **HTTP request:** ask the shipment API for shipments changed after the checkpoint minus 10 minutes
4. **Repeat for each page** until the API returns no next-page token
5. **Iterator:** one bundle per shipment
6. **Search rows** in `Data` by `shipment_id`
7. **Router:**
   - not found: **Add a row**
   - found: **Update the row**, and leave `owner` and `notes` unmapped so they are not overwritten
8. **Save the checkpoint:** the time this run *started*, only after every row has been written

## Why the last step matters

If the checkpoint is saved at the start and the run then fails, those changes are never fetched again.

Make.com writes rows one by one, so a failed run can leave some rows updated and others not. That is safe here, because the next run starts from the old checkpoint and updates the same rows again.

## Credit usage

Each shipment uses several operations (search, then add or update). Syncing only changes keeps this low. Running hourly instead of daily costs more mainly through the extra fixed steps in each run.

## Before sharing an exported blueprint

Remove connection IDs, sheet IDs, email addresses, API URLs with account details, and real names.
