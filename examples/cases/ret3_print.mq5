#property copyright "ex5lab collab cases"
#property version   "1.00"
#property strict

int Probe()
{
   return 3;
}

void OnStart()
{
   int v = Probe();
   Print("v=", v);
}
