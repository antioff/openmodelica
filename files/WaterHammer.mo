// Гидроудар: труба 1000 м, DN100, вода течёт из бака, задвижка в конце
// закрывается за 0,1 с. Модель проверяет пакет при сборке и служит примером.
// Ожидаемый скачок давления по Жуковскому: rho * a * v0.
model WaterHammer "Water hammer in a pipe, method of lines on a staggered grid"
  import Modelica.Units.SI;
  import Modelica.Constants.pi;
  parameter Integer n = 100 "Number of segments";
  parameter SI.Length L = 1000 "Pipe length";
  parameter SI.Diameter D = 0.1 "Inner diameter";
  parameter SI.Density rho = 1000 "Density";
  parameter SI.Velocity a = 1200 "Speed of sound in the pipe";
  parameter Real lambda = 0.02 "Friction factor";
  parameter SI.Velocity v0 = 1 "Velocity before the valve closes";
  parameter SI.Pressure p0 = 5e5 "Pressure in the tank (gauge)";
  parameter SI.Time tClose = 0.1 "Time of closing";
  parameter SI.Time tStart = 1 "Start of closing";
  final parameter SI.Length dx = L/n;
  final parameter SI.Pressure pEnd0 = p0 - lambda*L/D*rho*v0^2/2;
  SI.Pressure p[n](start = {p0 - lambda*(i - 0.5)*dx/D*rho*v0^2/2 for i in 1:n}, each fixed = true);
  SI.Velocity v[n](each start = v0, each fixed = true);
  SI.Velocity vValve "Velocity at the valve";
  SI.Pressure pValve = p[n] "Pressure at the valve";
  Real opening "Valve opening, 1 is open";
equation
  opening = if time < tStart then 1 elseif time > tStart + tClose then 0 else 1 - (time - tStart)/tClose;
  vValve = opening*v0*sqrt(max(p[n], 0)/pEnd0);
  // скорость на входе каждого участка, давление в его середине
  der(v[1]) = -(p[1] - p0)/(rho*dx/2) - lambda/(2*D)*v[1]*abs(v[1]);
  for i in 2:n loop
    der(v[i]) = -(p[i] - p[i - 1])/(rho*dx) - lambda/(2*D)*v[i]*abs(v[i]);
  end for;
  for i in 1:n - 1 loop
    der(p[i]) = -rho*a^2*(v[i + 1] - v[i])/dx;
  end for;
  der(p[n]) = -rho*a^2*(vValve - v[n])/dx;
  annotation(experiment(StopTime = 6, Interval = 0.002, Tolerance = 1e-6));
end WaterHammer;
